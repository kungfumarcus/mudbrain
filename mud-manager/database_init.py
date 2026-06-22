import asyncpg


async def initialize_schema(conn: asyncpg.Connection) -> None:
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version    INTEGER PRIMARY KEY,
            applied_at TIMESTAMPTZ DEFAULT NOW()
        )
    """)

    applied = {r["version"] for r in await conn.fetch("SELECT version FROM schema_migrations")}

    for version, sql in _MIGRATIONS:
        if version not in applied:
            await conn.execute(sql)
            await conn.execute("INSERT INTO schema_migrations (version) VALUES ($1)", version)
            print(f"[db] applied migration {version}", flush=True)


_MIGRATIONS = [
    (1, """
        CREATE TABLE IF NOT EXISTS agents (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_name      VARCHAR(50) UNIQUE NOT NULL,
            character_name  VARCHAR(50) UNIQUE,
            character_class VARCHAR(20),
            password        VARCHAR(100),
            status          VARCHAR(20) DEFAULT 'spawning',
            system_prompt   TEXT NOT NULL DEFAULT '',
            general         TEXT DEFAULT '',
            created_at      TIMESTAMPTZ DEFAULT NOW(),
            tokens_used     BIGINT NOT NULL DEFAULT 0
        )
    """),
    (2, """
        CREATE TABLE IF NOT EXISTS characters (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id    UUID NOT NULL REFERENCES agents(id),
            status      VARCHAR(20) DEFAULT 'active',
            death_cause VARCHAR(50),
            started_at  TIMESTAMPTZ DEFAULT NOW(),
            ended_at    TIMESTAMPTZ
        )
    """),
    (3, """
        CREATE TABLE IF NOT EXISTS session_log (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            character_id UUID NOT NULL REFERENCES characters(id),
            logged_at    TIMESTAMPTZ DEFAULT NOW(),
            direction    VARCHAR(8) NOT NULL,
            raw_text     TEXT NOT NULL
        )
    """),
    (4, """
        CREATE TABLE IF NOT EXISTS llm_interactions (
            id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            character_id       UUID NOT NULL REFERENCES characters(id),
            requested_at       TIMESTAMPTZ DEFAULT NOW(),
            responded_at       TIMESTAMPTZ,
            mud_buffer         TEXT,
            last_commands      JSONB,
            response_raw       TEXT,
            actions            JSONB,
            immediate_written  TEXT,
            general_written    TEXT,
            input_tokens       INTEGER,
            output_tokens      INTEGER,
            cache_read_tokens  INTEGER,
            cache_write_tokens INTEGER,
            model_used         VARCHAR(100),
            error              TEXT
        )
    """),
    (5, """
        ALTER TABLE agents
            ADD COLUMN IF NOT EXISTS tokens_used BIGINT NOT NULL DEFAULT 0
    """),
    (6, """
        ALTER TABLE llm_interactions
            ALTER COLUMN requested_at TYPE TIMESTAMPTZ
                USING requested_at AT TIME ZONE 'UTC',
            ALTER COLUMN responded_at TYPE TIMESTAMPTZ
                USING responded_at AT TIME ZONE 'UTC'
    """),
    (7, """
        ALTER TABLE agents
            ALTER COLUMN created_at TYPE TIMESTAMPTZ
                USING created_at AT TIME ZONE 'UTC'
    """),
    (8, """
        ALTER TABLE characters
            ALTER COLUMN started_at TYPE TIMESTAMPTZ
                USING started_at AT TIME ZONE 'UTC',
            ALTER COLUMN ended_at TYPE TIMESTAMPTZ
                USING ended_at AT TIME ZONE 'UTC'
    """),
    (9, """
        ALTER TABLE session_log
            ALTER COLUMN logged_at TYPE TIMESTAMPTZ
                USING logged_at AT TIME ZONE 'UTC'
    """),
]
