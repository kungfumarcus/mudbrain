"""agent-host: manages one agent's MUD connection and LLM loop."""

import asyncio

from fastapi import FastAPI

from agent_loop import AgentLoop
from settings import settings

app = FastAPI(title="agent-host")

_loop: AgentLoop | None = None


@app.on_event("startup")
async def startup() -> None:
    global _loop
    _loop = AgentLoop(
        manager_url=settings.manager_url,
        mud_host=settings.mud_host,
        mud_port=settings.mud_port,
        db_url=settings.database_url,
    )
    asyncio.create_task(_loop.run())
    print("agent-host ready")


@app.get("/health")
async def health() -> dict:
    state = _loop.state if _loop else "not_started"
    if state in ("stopped", "not_started"):
        print(f"[health] UNHEALTHY: loop state={state}", flush=True)
        from fastapi import Response
        return Response(content=f"loop state={state}", status_code=503)
    return {"status": "healthy", "service": "agent-host", "loop_state": state}
