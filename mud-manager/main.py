"""mud-manager: LLM broker, agent lifecycle, news generation."""

import asyncio
import json
import os

import asyncpg
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from shared.database import get_db_connection
from database_init import initialize_schema

app = FastAPI(title="mud-manager")

# agent_id -> websocket, for broker connections
_broker_connections: dict[str, WebSocket] = {}


@app.on_event("startup")
async def startup() -> None:
    conn = await get_db_connection()
    try:
        await initialize_schema(conn)
    finally:
        await conn.close()
    print("mud-manager ready")


@app.get("/health")
async def health() -> dict:
    return {
        "status": "healthy",
        "service": "mud-manager",
        "connected_agents": len(_broker_connections),
    }


@app.websocket("/broker")
async def broker(websocket: WebSocket) -> None:
    await websocket.accept()
    agent_id: str | None = None
    try:
        # First message must identify the agent
        envelope = await websocket.receive_json()
        agent_id = envelope["agent_id"]
        _broker_connections[agent_id] = websocket
        print(f"Agent {agent_id} connected to broker")

        while True:
            request = await websocket.receive_json()
            # TODO: call LiteLLM with request payload, return parsed response
            # See specs/mud_manager.md — broker protocol and LiteLLM integration
            response = {
                "actions": [],
                "immediate": "",
                "general": request.get("general", ""),
            }
            await websocket.send_json(response)

    except WebSocketDisconnect:
        pass
    finally:
        if agent_id:
            _broker_connections.pop(agent_id, None)
            print(f"Agent {agent_id} disconnected from broker")
