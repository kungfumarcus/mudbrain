"""MudBrain News Network - Claude API integration for narrative generation."""

from fastapi import FastAPI
import asyncio
import sys
import os

# Add shared library to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'mudbrain-shared'))

from database import get_postgres_connection, setup_postgres_listener
from claude_client import generate_agent_narrative

app = FastAPI(title="MudBrain News Network")

async def handle_agent_actions(connection, pid, channel, payload):
    """Process agent actions for narrative generation."""
    print(f"News event: {payload}")
    
    if "agent_action" in payload:
        agent_id = payload.split(":")[1]
        narrative = await generate_agent_narrative(agent_id)
        if narrative:
            print(f"Generated narrative for {agent_id}: {narrative[:100]}...")

@app.on_event("startup")
async def startup():
    """Initialize news network and start listening for agent events."""
    print("Starting MudBrain News Network...")
    
    # Setup database event listener for agent actions
    conn = await get_postgres_connection()
    await setup_postgres_listener(conn, 'agent_actions', handle_agent_actions)
    print("News Network ready - monitoring agent activities")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "mudbrain-news"}

@app.get("/latest-stories")
async def get_latest_stories():
    """Get recent generated narratives."""
    # Placeholder for story retrieval
    return {"stories": ["Agent adventures in the MUD world..."]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
