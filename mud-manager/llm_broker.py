"""LLM interface: LiteLLM calls, prompt caching, and action logging."""

import asyncio
import json
import re
from pathlib import Path
from typing import Any

import asyncpg
import litellm
import yaml
from fastapi import APIRouter, BackgroundTasks

import console
from settings import settings

router = APIRouter()

_pool: asyncpg.Pool | None = None

_PROMPTS_DIR = Path(__file__).parent / "prompts"
_SYSTEM_PROMPT = (_PROMPTS_DIR / "system_prompt.txt").read_text()
_WORLD_GUIDE = (_PROMPTS_DIR / "world_guide.txt").read_text()


def set_pool(pool: asyncpg.Pool) -> None:
    global _pool
    _pool = pool


async def _agent_stats(conn: asyncpg.Connection, agent_id: str) -> dict:
    row = await conn.fetchrow(
        "SELECT death_count, cycles_this_life FROM agents WHERE id = $1",
        agent_id,
    )
    total_cycles = await conn.fetchval(
        "SELECT COUNT(*) FROM llm_interactions WHERE agent_id = $1",
        agent_id,
    ) or 0
    return {
        "total_cycles": total_cycles,
        "deaths": row["death_count"] if row else 0,
        "cycles_this_life": row["cycles_this_life"] if row else 0,
    }


def _render(template: str, variables: dict) -> str:
    result = template
    for k, v in variables.items():
        result = result.replace(f"${k}", str(v))
    return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_yaml_str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return yaml.dump(value, default_flow_style=False, allow_unicode=True).rstrip()


# ---------------------------------------------------------------------------
# Response parsing
# ---------------------------------------------------------------------------

def _parse_response(text: str) -> tuple[dict | None, str | None]:
    """Parse a YAML dict from LLM output.

    Tries direct parse, then markdown fence extraction.
    Returns (parsed_dict, error_message).
    """
    def _try(s: str) -> dict | None:
        try:
            result = yaml.safe_load(s)
            if isinstance(result, dict):
                return result
        except yaml.YAMLError:
            pass
        return None

    parsed = _try(text)
    if parsed is not None:
        return parsed, None

    match = re.search(r"```(?:yaml)?\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        parsed = _try(match.group(1))
        if parsed is not None:
            return parsed, None

    return None, f"YAML parse failed: {text[:200]}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def call_with_context(
    system_prompt: str,
    user_content: str,
    general: Any = None,
    model: str | None = None,
) -> tuple[dict, dict | None, str | None]:
    """LLM call with cached system prompt and cached general memory block.

    general is placed in a separate cached user block so the LLM pays cache-write
    tokens only when it changes — unchanged general costs only cache-read tokens.

    Returns (parsed_response, usage_dict, error_str).
    """
    model = model or settings.llm_model
    empty = {"actions": [], "immediate": None, "general": None}

    user_blocks = []
    if general is not None:
        user_blocks.append({
            "type": "text",
            "text": f"## general\n{_to_yaml_str(general)}",
            "cache_control": {"type": "ephemeral"},
        })
    user_blocks.append({"type": "text", "text": user_content})

    try:
        response = await litellm.acompletion(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": [
                        {
                            "type": "text",
                            "text": system_prompt,
                            "cache_control": {"type": "ephemeral"},
                        }
                    ],
                },
                {"role": "user", "content": user_blocks},
            ],
            timeout=30,
        )

        raw = response.choices[0].message.content
        usage = response.usage
        usage_dict = {
            "input_tokens": getattr(usage, "prompt_tokens", None),
            "output_tokens": getattr(usage, "completion_tokens", None),
            "cache_read_tokens": getattr(usage, "cache_read_input_tokens", None),
            "cache_write_tokens": getattr(usage, "cache_creation_input_tokens", None),
            "total_tokens": getattr(usage, "total_tokens", None),
            "model_used": model,
        }

        parsed, parse_error = _parse_response(raw)
        if parsed is None:
            return empty, usage_dict, parse_error

        actions = parsed.get("actions")
        if actions is not None and not isinstance(actions, list):
            return empty, usage_dict, f"'actions' must be a YAML list, got: {type(actions).__name__}"

        parsed.setdefault("actions", [])
        parsed.setdefault("immediate", None)
        parsed.setdefault("general", None)
        return parsed, usage_dict, None

    except Exception as exc:
        return empty, None, str(exc)


@router.post("/llm")
async def llm_endpoint(body: dict, background_tasks: BackgroundTasks) -> dict:
    agent_id = body.get("agent_id")
    use_guide = body.get("general") is None or body.get("world_guide_requested", False)

    # Select and render system prompt
    if use_guide and _pool and agent_id:
        async with _pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT character_name, character_class FROM agents WHERE id = $1", agent_id
            )
            stats = await _agent_stats(conn, agent_id)
        char_class = (row["character_class"] or "warrior").lower() if row else "warrior"
        starting_weapon = "a staff" if char_class in ("cleric", "mage") else "a dagger"
        variables = {
            "character_name": row["character_name"] if row else "",
            "character_class": char_class.capitalize(),
            "starting_weapon": starting_weapon,
            "output_token_weight": settings.output_token_weight,
            **stats,
        }
        system_prompt = _render(_WORLD_GUIDE, variables)
    else:
        async with _pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT character_name, character_class FROM agents WHERE id = $1", agent_id
            ) if _pool and agent_id else None
        char_class = (row["character_class"] or "warrior").lower() if row else "warrior"
        system_prompt = _render(_SYSTEM_PROMPT, {
            "character_name": row["character_name"] if row else "",
            "character_class": char_class.capitalize(),
            "output_token_weight": settings.output_token_weight,
        })

    response, usage, error = await call_with_context(
        system_prompt=system_prompt,
        user_content=body["user_content"],
        general=body.get("general"),
        model=body.get("model"),
    )
    if error:
        print(f"[llm_broker] error: {error}")
    if not error and agent_id and _pool:
        actions = response.get("actions") or []
        if actions:
            background_tasks.add_task(_log_actions, agent_id, actions)
    return {**response, "usage": usage, "error": error}


async def _log_actions(agent_id: str, actions: list[str]) -> None:
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT character_name, character_class FROM agents WHERE id = $1",
            agent_id,
        )
    if row:
        for action in actions:
            await console.log(row["character_name"], row["character_class"], f'"{action}"')


async def call_once(prompt: str, system: str | None = None) -> str:
    """One-shot LLM call with no caching or throttling. For lifecycle use: name generation."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = await litellm.acompletion(
        model=settings.llm_model,
        messages=messages,
        timeout=30,
    )
    return response.choices[0].message.content.strip()
