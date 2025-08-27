"""Graph-PPO Agent implementation (shell version for connectivity testing)."""

import asyncio
import json
from datetime import datetime

class GraphPPOAgent:
    """Simplified Graph-PPO agent for shell testing."""
    
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.postgres_conn = None
        self.neo4j_driver = None
        
    async def initialize(self):
        """Initialize database connections."""
        # Import here to avoid circular imports
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'mudbrain-shared'))
        
        from database import get_postgres_connection, get_neo4j_connection
        
        self.postgres_conn = await get_postgres_connection()
        self.neo4j_driver = get_neo4j_connection(self.agent_id)
        print(f"Agent {self.agent_id} initialized with database connections")
        
    async def process_mud_message(self, message: str):
        """Process incoming MUD message."""
        print(f"Agent {self.agent_id} received: {message[:50]}...")
        
        # Log message to PostgreSQL
        await self.postgres_conn.execute("""
            INSERT INTO mud_message (agent_id, message_text, message_type)
            VALUES ($1, $2, $3)
        """, self.agent_id, message, "incoming")
        
        # Simple response logic for testing
        if "look" in message.lower():
            response = "look\n"
        elif ">" in message:  # Command prompt
            response = "say Hello from Graph-PPO agent!\n"
        else:
            response = None
            
        if response:
            await self.send_mud_command(response.strip())
            
    async def send_mud_command(self, command: str):
        """Send command to MUD server."""
        print(f"Agent {self.agent_id} sending: {command}")
        
        # Log action to PostgreSQL
        action_data = {"command": command, "timestamp": datetime.now().isoformat()}
        await self.postgres_conn.execute("""
            INSERT INTO agent_action (agent_id, action_type, action_data, success)
            VALUES ($1, $2, $3, $4)
        """, self.agent_id, "mud_command", json.dumps(action_data), True)
