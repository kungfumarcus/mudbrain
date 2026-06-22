"""LLM interface: LiteLLM calls, prompt caching, and action logging."""

import asyncio
import json
import re

import asyncpg
import litellm
from fastapi import APIRouter, BackgroundTasks

import console
from settings import settings

router = APIRouter()

_pool: asyncpg.Pool | None = None


def set_pool(pool: asyncpg.Pool) -> None:
    global _pool
    _pool = pool


# ---------------------------------------------------------------------------
# Response parsing
# ---------------------------------------------------------------------------

def _parse_response(text: str) -> dict | None:
    """Extract a JSON object from LLM output.

    Tries direct parse, then markdown fence, then a broad regex scan.
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    match = re.search(r"\{[^{}]*\"actions\"[^{}]*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def call_with_context(
    system_prompt: str,
    user_content: str,
    general: str = "",
    model: str | None = None,
) -> tuple[dict, dict | None, str | None]:
    """LLM call with cached system prompt and cached general memory block.

    general is placed in a separate cached user block so the LLM pays cache-write
    tokens only when it changes — unchanged general costs only cache-read tokens.

    Returns (parsed_response, usage_dict, error_str).
    """
    model = model or settings.llm_model
    empty = {"actions": [], "immediate": "", "general": ""}

    # Build user message blocks: optional cached general + current-turn content
    user_blocks = []
    if general:
        user_blocks.append({
            "type": "text",
            "text": f"## general\n{general}",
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


        parsed = _parse_response(raw)
        if parsed is None:
            return empty, usage_dict, f"JSON parse failed: {raw[:200]}"

        parsed.setdefault("actions", [])
        parsed.setdefault("immediate", "")
        parsed.setdefault("general", "")
        return parsed, usage_dict, None

    except Exception as exc:
        return empty, None, str(exc)


@router.post("/llm")
async def llm_endpoint(body: dict, background_tasks: BackgroundTasks) -> dict:
    response, usage, error = await call_with_context(
        system_prompt=body["system_prompt"],
        user_content=body["user_content"],
        general=body.get("general", ""),
        model=body.get("model"),
    )
    if error:
        print(f"[llm_broker] error: {error}")
    agent_id = body.get("agent_id")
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
