# Database Schema

Single PostgreSQL instance. All services read and write here.

## Conceptual split

**Agent tables** — relate to the persistent AI entity. This is what gets culled, seeded, and carries lineage.

**Character tables** — relate to a specific MUD character the agent is currently or previously controlling. One active character per agent at a time.

---

## Agent tables

### agents

```sql
CREATE TABLE agents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name      VARCHAR(50) UNIQUE NOT NULL,   -- human-readable system identifier
    character_name  VARCHAR(50) UNIQUE,            -- MUD character name; null until first creation completes
    character_class VARCHAR(20),                   -- fixed for agent lifetime
    character_race  VARCHAR(20),                   -- fixed for agent lifetime
    password        VARCHAR(100),                  -- MUD login password for this agent's user account
    status          VARCHAR(20) DEFAULT 'spawning', -- spawning / active / culled
    system_prompt   TEXT NOT NULL,
    general         TEXT DEFAULT '',               -- LLM-written world knowledge, persists across characters
    generation      INTEGER DEFAULT 0,             -- incremented each time a new agent is seeded from this one
    parent_agent_id UUID REFERENCES agents(id),    -- set if seeded from another agent
    created_at      TIMESTAMP DEFAULT NOW()
);
```

`character_class` and `character_race` are fixed for the agent's lifetime so that `general` context remains relevant across deaths. On respawn the agent always re-enters as the same MUD character. When a new agent is seeded from a top performer, it receives the same class and race so the inherited `general` context stays applicable.

`general` is updated after every LLM response and persists when a character dies.

When an agent is culled, mud-manager sets `status = 'culled'` and issues a `freeze` command for the MUD character. Culled agents are never reassigned.

---

## Character tables

### characters

One row per life. Created when the agent-host begins a new session. Identity fields (name, class, race) are not stored here — they are fixed on the `agents` row.

```sql
CREATE TABLE characters (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id    UUID REFERENCES agents(id),
    immediate   TEXT DEFAULT '',               -- LLM-written current plan/situation; cleared on death
    status      VARCHAR(20) DEFAULT 'active',  -- active / dead / culled
    death_cause VARCHAR(50),                   -- combat / starvation / drowning / falling / poison / unknown
    xp_gained   INTEGER DEFAULT 0,             -- updated from MUD output during play
    started_at  TIMESTAMP DEFAULT NOW(),
    ended_at    TIMESTAMP                      -- null while active
);
```

`xp_gained` is incremented by the agent-host whenever it detects `You receive X experience points.` in MUD output.

`immediate` is updated after every LLM response. On death, it is cleared before the row is closed.

Fitness is derived from this table: `xp_gained / extract(epoch from (ended_at - started_at))` gives XP per second. mud-manager queries completed rows when scoring the population for culling.

### session_log

Full transcript of a character's session — both incoming MUD text and outgoing agent commands.

```sql
CREATE TABLE session_log (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    character_id    UUID REFERENCES characters(id),
    logged_at       TIMESTAMP DEFAULT NOW(),
    direction       VARCHAR(8) NOT NULL,  -- 'mud' (inbound) or 'agent' (outbound)
    raw_text        TEXT NOT NULL
);
```

The row for this character exists from the moment the agent-host connects (before creation completes), so logging can start immediately.

Never read back into the agent loop. Used for debugging and news generation queries.

### llm_interactions

Log of every LLM request/response pair.

```sql
CREATE TABLE llm_interactions (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    character_id      UUID REFERENCES characters(id),
    requested_at      TIMESTAMP DEFAULT NOW(),
    responded_at      TIMESTAMP,
    mud_buffer        TEXT,
    last_commands     JSONB,
    response_raw       TEXT,
    actions            JSONB,
    immediate_written  TEXT,
    general_written    TEXT,
    input_tokens       INTEGER,
    output_tokens      INTEGER,
    cache_read_tokens  INTEGER,  -- tokens served from cache (cheap)
    cache_write_tokens INTEGER,  -- tokens written to cache (one-time cost)
    model_used         VARCHAR(100),  -- model that served this call
    error             TEXT
);
```

### news

Narrative output from news generation. Not tied to a specific character.

```sql
CREATE TABLE news (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generated_at TIMESTAMP DEFAULT NOW(),
    narrative    TEXT NOT NULL
);
```

---

## Notes

`agents` and `characters` are updated in place. All other tables are append-only.

To query all history for an agent: `JOIN characters ON characters.agent_id = agents.id`, then join further to `session_log` or `llm_interactions` via `character_id`.
