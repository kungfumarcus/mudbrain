"""mud-manager entry point."""

import asyncpg
from fastapi import FastAPI

from database_init import initialize_schema
from settings import settings
import llm_broker
import agent_manager
import observer

app = FastAPI(title="mud-manager")
app.include_router(llm_broker.router)
app.include_router(agent_manager.router)


@app.on_event("startup")
async def startup() -> None:
    pool = await asyncpg.create_pool(settings.database_url)
    agent_manager.set_pool(pool)
    llm_broker.set_pool(pool)
    async with pool.acquire() as conn:
        await initialize_schema(conn)
    await observer.connect(settings.mud_host, settings.mud_port, settings.observer_password)
    try:
        await llm_broker.call_once("ping")
    except Exception as e:
        print(f"[startup] LLM warmup failed (non-fatal): {e}", flush=True)
    print(f"mud-manager ready — model: {settings.llm_model}")


@app.get("/health")
async def health() -> dict:
    issues = []
    if observer._conn is None or not observer._conn.connected:
        issues.append("observer not connected")
    if issues:
        print(f"[health] UNHEALTHY: {', '.join(issues)}", flush=True)
        from fastapi import Response
        return Response(content=str(issues), status_code=503)
    return {"status": "healthy", "service": "mud-manager"}
