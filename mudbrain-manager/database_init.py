"""PostgreSQL schema initialization for MudBrain."""

import asyncpg
import os

async def initialize_postgres_schema():
    """Create PostgreSQL tables if they don't exist."""
    conn = await asyncpg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        user=os.getenv("POSTGRES_USER", "mudbrain"),
        password=os.getenv("POSTGRES_PASSWORD", "mudbrain"),
        database=os.getenv("POSTGRES_DB", "mudbrain")
    )
    
    # Create tables
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS agent (
            agent_id VARCHAR(50) PRIMARY KEY,
            agent_name VARCHAR(100) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'created',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            neo4j_database VARCHAR(100) NOT NULL,
            current_character_name VARCHAR(50)
        );
    """)
    
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS mud_message (
            message_id SERIAL PRIMARY KEY,
            agent_id VARCHAR(50) REFERENCES agent(agent_id),
            message_text TEXT NOT NULL,
            message_type VARCHAR(50) NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            character_name VARCHAR(50)
        );
    """)
    
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS agent_action (
            action_id SERIAL PRIMARY KEY,
            agent_id VARCHAR(50) REFERENCES agent(agent_id),
            action_type VARCHAR(50) NOT NULL,
            action_data JSONB NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            success BOOLEAN NOT NULL
        );
    """)
    
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS mud_message_match (
            match_id SERIAL PRIMARY KEY,
            message_id INTEGER REFERENCES mud_message(message_id),
            pattern_name VARCHAR(100) NOT NULL,
            extracted_data JSONB,
            confidence FLOAT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS ppo_model_checkpoint (
            checkpoint_id SERIAL PRIMARY KEY,
            agent_id VARCHAR(50) REFERENCES agent(agent_id),
            model_data BYTEA NOT NULL,
            training_step INTEGER NOT NULL,
            performance_metrics JSONB,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS agent_resource_usage (
            usage_id SERIAL PRIMARY KEY,
            agent_id VARCHAR(50) REFERENCES agent(agent_id),
            cpu_percent FLOAT,
            memory_mb INTEGER,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    await conn.close()
    print("PostgreSQL schema initialized successfully")
