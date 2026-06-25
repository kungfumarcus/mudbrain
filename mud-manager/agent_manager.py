"""Agent lifecycle REST API: creation, assignment, and death notification."""

import secrets
from datetime import timedelta

import asyncpg
from fastapi import APIRouter, BackgroundTasks, Body, HTTPException

import console
import llm_broker
from settings import settings

router = APIRouter()

_pool: asyncpg.Pool | None = None

_CLASSES = ["warrior", "thief", "cleric", "mage"]

_AGENT_COLUMNS = """
    id, character_name, character_class, password, general, immediate, agent_host_name
"""


def set_pool(pool: asyncpg.Pool) -> None:
    global _pool
    _pool = pool


@router.post("/agents", status_code=201)
async def create_agent(body: dict = Body(...)) -> dict:
    """Register a new player. MUD login happens on first /assign."""
    name = body.get("name", "").strip()
    if not name:
        raise HTTPException(status_code=422, detail="name required")
    password = body.get("password", "").strip()
    if not password:
        raise HTTPException(status_code=422, detail="password required")
    character_class = body.get("character_class", "warrior").strip().lower()

    async with _pool.acquire() as conn:
        try:
            agent_id = await conn.fetchval(
                """
                INSERT INTO agents (agent_name, character_name, password, character_class, status)
                VALUES ($1, $2, $3, $4, 'active')
                RETURNING id
                """,
                name, name, password, character_class,
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="name already exists")

    return {"agent_id": str(agent_id), "character_name": name}


@router.post("/assign")
async def assign(background_tasks: BackgroundTasks, body: dict = Body(default={})) -> dict:
    """Called by agent-host on startup. Returns credentials for one player."""
    agent_host_name = body.get("agent_host_name", "unknown")
    timeout = timedelta(seconds=settings.agent_session_timeout_seconds)

    async with _pool.acquire() as conn:
        agent = await conn.fetchrow(
            f"""
            SELECT {_AGENT_COLUMNS}
            FROM agents
            WHERE status = 'active' AND agent_host_name = $1
            LIMIT 1
            """,
            agent_host_name,
        )

        is_new = False
        if agent is None:
            agent = await conn.fetchrow(
                f"""
                SELECT {_AGENT_COLUMNS}
                FROM agents
                WHERE status = 'active' AND agent_host_name IS NULL
                LIMIT 1
                """
            )

        if agent is None:
            agent = await conn.fetchrow(
                f"""
                SELECT {_AGENT_COLUMNS}
                FROM agents a
                WHERE a.status = 'active'
                  AND a.agent_host_name IS NOT NULL
                  AND NOT EXISTS (
                    SELECT 1 FROM session_log sl
                    WHERE sl.agent_id = a.id
                      AND sl.logged_at > NOW() - $1::interval
                  )
                LIMIT 1
                """,
                timeout,
            )

        if agent is None:
            agent = await _create_agent(conn)
            is_new = True

        if agent["agent_host_name"] != agent_host_name:
            await conn.execute(
                "UPDATE agents SET agent_host_name = $1 WHERE id = $2",
                agent_host_name,
                agent["id"],
            )

    char_class = agent["character_class"] or "warrior"
    if is_new:
        background_tasks.add_task(
            console.log, agent["character_name"], char_class, "created"
        )
    return {
        "agent_id": str(agent["id"]),
        "character_name": agent["character_name"],
        "character_class": char_class,
        "password": agent["password"],
        "general": agent["general"] or "",
        "immediate": agent["immediate"] or "",
    }


async def _create_agent(conn) -> asyncpg.Record:
    """Lazily create a new player when none are available for assignment."""
    name = await _generate_name(conn)
    character_class = secrets.choice(_CLASSES)
    password = secrets.token_hex(4)

    agent_id = await conn.fetchval(
        """
        INSERT INTO agents (agent_name, character_name, password, character_class, status)
        VALUES ($1, $2, $3, $4, 'active')
        RETURNING id
        """,
        name, name, password, character_class,
    )

    return await conn.fetchrow(
        f"SELECT {_AGENT_COLUMNS} FROM agents WHERE id = $1",
        agent_id,
    )


async def _generate_name(conn) -> str:
    """Generate a unique fantasy name via LLM, retrying with feedback on errors."""
    error: str | None = None
    for _ in range(5):
        prompt = (
            "Generate a single fantasy RPG character name. "
            "Letters only, no numbers or punctuation, 2-20 characters. "
            "Reply with ONLY the name."
        )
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


@router.post("/death/{agent_id}")
async def report_death(
    agent_id: str,
    body: dict = Body(...),
    background_tasks: BackgroundTasks = None,
) -> dict:
    """Record a MUD death. Player resurrects in-place; host lease unchanged."""
    cause = body.get("cause", "unknown")
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT character_name, character_class FROM agents WHERE id = $1",
            agent_id,
        )
        await conn.execute(
            """
            INSERT INTO death_events (agent_id, cause) VALUES ($1, $2)
            """,
            agent_id,
            cause,
        )
        await conn.execute(
            """
            UPDATE agents
            SET death_count = death_count + 1, cycles_this_life = 0
            WHERE id = $1
            """,
            agent_id,
        )
    if row and background_tasks:
        background_tasks.add_task(
            console.log,
            row["character_name"],
            row["character_class"],
            f"died ({cause})",
        )
    return {"ok": True}
