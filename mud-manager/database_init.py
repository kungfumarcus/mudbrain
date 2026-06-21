import asyncpg


async def initialize_schema(conn: asyncpg.Connection) -> None:
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS agents (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_name      VARCHAR(50) UNIQUE NOT NULL,
            character_name  VARCHAR(50) UNIQUE,
            character_class VARCHAR(20),
            character_race  VARCHAR(20),
            status          VARCHAR(20) DEFAULT 'spawning',
            system_prompt   TEXT NOT NULL DEFAULT '',
            general         TEXT DEFAULT '',
            generation      INTEGER DEFAULT 0,
            parent_agent_id UUID REFERENCES agents(id),
            created_at      TIMESTAMP DEFAULT NOW()
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS characters (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id    UUID NOT NULL REFERENCES agents(id),
            immediate   TEXT DEFAULT '',
            status      VARCHAR(20) DEFAULT 'active',
            death_cause VARCHAR(50),
            xp_gained   INTEGER DEFAULT 0,
            started_at  TIMESTAMP DEFAULT NOW(),
            ended_at    TIMESTAMP
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS session_log (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            character_id UUID NOT NULL REFERENCES characters(id),
            logged_at    TIMESTAMP DEFAULT NOW(),
            direction    VARCHAR(8) NOT NULL,
            raw_text     TEXT NOT NULL
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS llm_interactions (
            id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            character_id      UUID NOT NULL REFERENCES characters(id),
            requested_at      TIMESTAMP DEFAULT NOW(),
            responded_at      TIMESTAMP,
            mud_buffer        TEXT,
            last_commands     JSONB,
            response_raw      TEXT,
            actions           JSONB,
            immediate_written TEXT,
            general_written   TEXT,
            error             TEXT
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            generated_at TIMESTAMP DEFAULT NOW(),
            narrative    TEXT NOT NULL
        )
    """)
