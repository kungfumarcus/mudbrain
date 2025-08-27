"""MudBrain Agent Host - Runs individual Graph-PPO agents."""

from fastapi import FastAPI
import asyncio
import sys
import os

# Add shared library to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'mudbrain-shared'))

from database import get_postgres_connection, get_neo4j_connection
from agent_runner import GraphPPOAgent

app = FastAPI(title="MudBrain Agent Host")

# Global agent instance
current_agent = None

async def mud_telnet_handler():
    """Handle telnet connection to MUD server."""
    reader, writer = await asyncio.open_connection('mud-server', 4000)
    
    try:
        while True:
            data = await reader.read(1024)
            if not data:
                break
                
            message = data.decode('utf-8', errors='ignore')
            if current_agent:
                await current_agent.process_mud_message(message)
                
    except Exception as e:
        print(f"Telnet error: {e}")
    finally:
        writer.close()

@app.on_event("startup")
async def startup():
    """Initialize agent and start telnet connection."""
    global current_agent
    
    agent_id = os.getenv("AGENT_ID", "agent_001")
    print(f"Starting agent host for {agent_id}...")
    
    # Initialize agent
    current_agent = GraphPPOAgent(agent_id)
    await current_agent.initialize()
    
    # Start telnet connection to MUD
    asyncio.create_task(mud_telnet_handler())
    print(f"Agent {agent_id} ready and connected to MUD")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "mudbrain-agent", "agent_id": os.getenv("AGENT_ID")}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
