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
            id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_name       VARCHAR(50) UNIQUE NOT NULL,
            character_name   VARCHAR(50) UNIQUE,
            character_class  VARCHAR(20),
            password         VARCHAR(100),
            status           VARCHAR(20) DEFAULT 'active',
            general          TEXT DEFAULT '',
            immediate        TEXT DEFAULT '',
            agent_host_name  TEXT,
            death_count      INTEGER NOT NULL DEFAULT 0,
            cycles_this_life INTEGER NOT NULL DEFAULT 0,
            tokens_used      BIGINT NOT NULL DEFAULT 0,
            created_at       TIMESTAMPTZ DEFAULT NOW()
        )
    """),
    (2, """
        CREATE TABLE IF NOT EXISTS death_events (
            id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id UUID NOT NULL REFERENCES agents(id),
            cause    VARCHAR(50),
            died_at  TIMESTAMPTZ DEFAULT NOW()
        )
    """),
    (3, """
        CREATE TABLE IF NOT EXISTS session_log (
            id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id  UUID NOT NULL REFERENCES agents(id),
            logged_at TIMESTAMPTZ DEFAULT NOW(),
            direction VARCHAR(8) NOT NULL,
            raw_text  TEXT NOT NULL
        )
    """),
    (4, """
        CREATE TABLE IF NOT EXISTS llm_interactions (
            id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id             UUID NOT NULL REFERENCES agents(id),
            requested_at         TIMESTAMPTZ DEFAULT NOW(),
            responded_at         TIMESTAMPTZ,
            mud_buffer           TEXT,
            last_commands        JSONB,
            response_raw         TEXT,
            actions              JSONB,
            immediate_written    TEXT,
            general_written      TEXT,
            input_tokens         INTEGER,
            output_tokens        INTEGER,
            cache_read_tokens    INTEGER,
            cache_write_tokens   INTEGER,
            model_used           VARCHAR(100),
            error                TEXT
        )
    """),
]
