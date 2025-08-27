"""Neo4j schema initialization for individual agents."""

from neo4j import AsyncGraphDatabase
import os

async def initialize_agent_neo4j(agent_id: str):
    """Create Neo4j database and schema for a specific agent."""
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "mudbrain")
    
    driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
    
    try:
        # Create database for agent (Neo4j Enterprise feature)
        # For Community edition, we'll use label prefixes instead
        database_name = f"agent_{agent_id}"
        
        async with driver.session(database=database_name) as session:
            # Create constraints and indexes
            await session.run("""
                CREATE CONSTRAINT agent_id_unique IF NOT EXISTS
                FOR (a:Agent) REQUIRE a.agent_id IS UNIQUE
            """)
            
            await session.run("""
                CREATE CONSTRAINT entity_id_unique IF NOT EXISTS  
                FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE
            """)
            
            await session.run("""
                CREATE CONSTRAINT location_id_unique IF NOT EXISTS
                FOR (l:Location) REQUIRE l.location_id IS UNIQUE
            """)
            
            await session.run("""
                CREATE INDEX entity_type_index IF NOT EXISTS
                FOR (e:Entity) ON (e.entity_type)
            """)
            
            # Create initial agent node
            await session.run("""
                MERGE (a:Agent {agent_id: $agent_id})
                SET a.created_at = datetime(),
                    a.status = 'active',
                    a.strategy = 'exploration'
            """, agent_id=agent_id)
            
        print(f"Neo4j schema initialized for agent {agent_id}")
        
    finally:
        await driver.close()
