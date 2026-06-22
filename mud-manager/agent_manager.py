"""Agent lifecycle REST API: creation, assignment, and death notification."""

import secrets

import asyncpg
from fastapi import APIRouter, BackgroundTasks, Body, HTTPException

import console
import llm_broker
from prompts import build_system_prompt
from settings import settings

router = APIRouter()

_pool: asyncpg.Pool | None = None

_CLASSES = ["warrior", "thief", "cleric", "mage"]


def set_pool(pool: asyncpg.Pool) -> None:
    global _pool
    _pool = pool


@router.post("/agents", status_code=201)
async def create_agent(body: dict = Body(...)) -> dict:
    """Register a new agent. mud-manager drives MUD character creation via /assign."""
    name = body.get("name", "").strip()
    if not name:
        raise HTTPException(status_code=422, detail="name required")
    password = body.get("password", "").strip()
    if not password:
        raise HTTPException(status_code=422, detail="password required")
    character_class = body.get("character_class", "warrior").strip().lower()
    system_prompt = body.get("system_prompt") or build_system_prompt(
        name, character_class, settings.output_token_weight
    )

    async with _pool.acquire() as conn:
        try:
            agent_id = await conn.fetchval(
                """
                INSERT INTO agents (agent_name, character_name, password, character_class, system_prompt, status)
                VALUES ($1, $2, $3, $4, $5, 'active')
                RETURNING id
                """,
                name, name, password, character_class, system_prompt,
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="name already exists")

    return {"agent_id": str(agent_id), "character_name": name}


@router.post("/assign")
async def assign(background_tasks: BackgroundTasks) -> dict:
    """Called by agent-host on startup. Returns credentials for one unallocated agent.
    If none exist, a new agent is created lazily."""
    async with _pool.acquire() as conn:
        agent = await conn.fetchrow(
            """
            SELECT id, character_name, character_class, password, system_prompt, general
            FROM agents
            WHERE status = 'active'
              AND NOT EXISTS (
                SELECT 1 FROM characters
                WHERE agent_id = agents.id AND status = 'active'
              )
            LIMIT 1
            """
        )

        is_new = agent is None
        if is_new:
            # Try to reuse an existing agent with a stale session before creating a new one
            agent = await conn.fetchrow(
                """
                SELECT id, character_name, character_class, password, system_prompt, general
                FROM agents WHERE status = 'active' LIMIT 1
                """
            )
            if agent:
                await conn.execute(
                    "UPDATE characters SET status = 'dead', death_cause = 'reassigned' WHERE agent_id = $1 AND status = 'active'",
                    agent["id"],
                )
                is_new = False
            else:
                agent = await _create_agent(conn)
                is_new = True

        character_id = await conn.fetchval(
            "INSERT INTO characters (agent_id) VALUES ($1) RETURNING id",
            agent["id"],
        )

    char_class = agent["character_class"] or "warrior"
    if is_new:
        background_tasks.add_task(console.log, agent["character_name"], char_class, "created")
    return {
        "agent_id": str(agent["id"]),
        "character_id": str(character_id),
        "character_name": agent["character_name"],
        "character_class": char_class,
        "password": agent["password"],
        "system_prompt": agent["system_prompt"],
        "general": agent["general"] or "",
    }


async def _create_agent(conn) -> asyncpg.Record:
    """Lazily create a new agent when none are available for assignment."""
    name = await _generate_name(conn)
    character_class = secrets.choice(_CLASSES)
    password = secrets.token_hex(4)  # 8 hex chars, within CircleMUD's 10-char limit
    system_prompt = build_system_prompt(name, character_class, settings.output_token_weight)

    agent_id = await conn.fetchval(
        """
        INSERT INTO agents (agent_name, character_name, password, character_class, system_prompt, status)
        VALUES ($1, $2, $3, $4, $5, 'active')
        RETURNING id
        """,
        name, name, password, character_class, system_prompt,
    )

    return await conn.fetchrow(
        "SELECT id, character_name, character_class, password, system_prompt, general FROM agents WHERE id = $1",
        agent_id,
    )


async def _generate_name(conn) -> str:
    """Generate a unique fantasy name via LLM, retrying with feedback on errors."""
    error: str | None = None
    for _ in range(5):
        prompt = "Generate a single fantasy RPG character name. Letters only, no numbers or punctuation, 2-20 characters. Reply with ONLY the name."
        if error:
            prompt += f" Previous attempt failed: {error}. Try a different name."
        raw = await llm_broker.call_once(prompt)
        name = raw.strip().split()[0][:20]

        if not name.isalpha():
            error = f"'{name}' contains non-letter characters"
            continue
        if await conn.fetchval("SELECT 1 FROM agents WHERE agent_name = $1", name):
            error = f"'{name}' is already taken"
            continue
        return name

    raise RuntimeError("Failed to generate a unique valid character name after 5 attempts")


@router.post("/death/{character_id}")
async def report_death(
    character_id: str,
    body: dict = Body(...),
    background_tasks: BackgroundTasks = None,
) -> dict:
    """Called by agent-host on death detection. Closes the characters row."""
    cause = body.get("cause", "unknown")
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT a.character_name, a.character_class
            FROM characters c JOIN agents a ON c.agent_id = a.id
            WHERE c.id = $1
            """,
            character_id,
        )
        await conn.execute(
            "UPDATE characters SET status = 'dead', death_cause = $1, ended_at = NOW() WHERE id = $2",
            cause, character_id,
        )
    if row and background_tasks:
        background_tasks.add_task(
            console.log, row["character_name"], row["character_class"], f"died ({cause})"
        )
    return {"ok": True}
