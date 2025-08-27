"""Database connection utilities for MudBrain services."""

import asyncpg
from neo4j import AsyncGraphDatabase
import os
from typing import Optional

async def get_postgres_connection() -> asyncpg.Connection:
    """Get async PostgreSQL connection."""
    return await asyncpg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        user=os.getenv("POSTGRES_USER", "mudbrain"),
        password=os.getenv("POSTGRES_PASSWORD", "mudbrain"),
        database=os.getenv("POSTGRES_DB", "mudbrain")
    )

def get_neo4j_connection(agent_id: str) -> AsyncGraphDatabase:
    """Get Neo4j connection for specific agent."""
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "mudbrain")
    
    # Each agent gets its own database
    database = f"agent_{agent_id}"
    
    return AsyncGraphDatabase.driver(uri, auth=(user, password), database=database)

async def setup_postgres_listener(connection: asyncpg.Connection, channel: str, callback):
    """Setup PostgreSQL LISTEN for database events."""
    await connection.add_listener(channel, callback)
