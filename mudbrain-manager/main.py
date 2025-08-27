"""MudBrain Manager - Database initialization and agent lifecycle management."""

from fastapi import FastAPI
import asyncio
import sys
import os

# Add shared library to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'mudbrain-shared'))

from database import get_postgres_connection, setup_postgres_listener
from database_init import initialize_postgres_schema
from neo4j_init import initialize_agent_neo4j

app = FastAPI(title="MudBrain Manager")

async def handle_agent_events(connection, pid, channel, payload):
    """Handle agent lifecycle events from database."""
    print(f"Agent event: {payload}")
    
    if "new_agent" in payload:
        agent_id = payload.split(":")[1]
        await initialize_agent_neo4j(agent_id)
        print(f"Initialized Neo4j for agent {agent_id}")

@app.on_event("startup")
async def startup():
    """Initialize databases and start event listeners."""
    print("Starting MudBrain Manager...")
    
    # Initialize PostgreSQL schema
    await initialize_postgres_schema()
    
    # Setup database event listener
    conn = await get_postgres_connection()
    await setup_postgres_listener(conn, 'agent_events', handle_agent_events)
    print("Manager ready - listening for agent events")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "mudbrain-manager"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
