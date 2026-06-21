"""agent-host: manages one agent's MUD connection and LLM loop."""

import asyncio
import os

from fastapi import FastAPI

from agent_loop import AgentLoop

app = FastAPI(title="agent-host")

_loop: AgentLoop | None = None


@app.on_event("startup")
async def startup() -> None:
    global _loop
    _loop = AgentLoop(
        broker_url=os.environ["BROKER_URL"],
        mud_host=os.environ["MUD_HOST"],
        mud_port=int(os.environ.get("MUD_PORT", "4000")),
        db_url=os.environ["DATABASE_URL"],
    )
    asyncio.create_task(_loop.run())
    print("agent-host ready")


@app.get("/health")
async def health() -> dict:
    return {
        "status": "healthy",
        "service": "agent-host",
        "agent_id": _loop.agent_id if _loop else None,
        "loop_state": _loop.state if _loop else "not_started",
    }
