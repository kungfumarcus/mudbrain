-- Character Creation Database Table
-- Stores generated names and character creation choices

CREATE TABLE character_creation (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID NOT NULL,
    
    -- Generated identity
    generated_name VARCHAR(100) NOT NULL,    -- From Claude API
    name_generation_prompt TEXT,             -- What we asked Claude
    name_generation_response TEXT,           -- Full Claude response
    
    -- Character choices (agent decisions)
    chosen_race VARCHAR(50),                 -- human/elf/dwarf/etc
    chosen_class VARCHAR(50),                -- warrior/mage/thief/etc
    chosen_stats JSONB,                      -- {"str": 18, "int": 12, etc}
    
    -- MUD interaction data
    mud_username VARCHAR(50) UNIQUE,         -- What got sent to MUD
    creation_prompts JSONB,                  -- All prompts we intercepted
    creation_responses JSONB,                -- All responses we sent
    
    -- Character outcome
    character_id VARCHAR(100),               -- Neo4j character node ID
    creation_successful BOOLEAN DEFAULT FALSE,
    failure_reason TEXT,                     -- If creation failed
    
    -- Timestamps
    creation_started_at TIMESTAMP DEFAULT NOW(),
    creation_completed_at TIMESTAMP,
    
    -- Foreign key
    FOREIGN KEY (agent_id) REFERENCES agent(id)
);

-- Indexes for efficient queries
CREATE INDEX idx_character_creation_agent_id ON character_creation(agent_id);
CREATE INDEX idx_character_creation_username ON character_creation(mud_username);
CREATE INDEX idx_character_creation_successful ON character_creation(creation_successful);
CREATE INDEX idx_character_creation_started ON character_creation(creation_started_at);

-- Example usage queries

-- Get all characters created by an agent
SELECT generated_name, chosen_race, chosen_class, creation_completed_at, creation_successful
FROM character_creation 
WHERE agent_id = $agent_id 
ORDER BY creation_started_at;

-- Get current active character for agent
SELECT cc.*, c.is_alive
FROM character_creation cc
JOIN character c ON cc.character_id = c.id
WHERE cc.agent_id = $agent_id 
  AND c.is_alive = true
  AND cc.creation_successful = true;

-- Track character creation success rate
SELECT 
    COUNT(*) as total_attempts,
    COUNT(*) FILTER (WHERE creation_successful = true) as successful_creations,
    COUNT(*) FILTER (WHERE creation_successful = false) as failed_creations,
    ROUND(
        COUNT(*) FILTER (WHERE creation_successful = true) * 100.0 / COUNT(*), 
        2
    ) as success_rate_percent
FROM character_creation
WHERE agent_id = $agent_id;
