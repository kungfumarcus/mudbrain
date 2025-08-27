# Agent Management Database Schema

## Overview
PostgreSQL schema for agent lifecycle management, separate from the self-speccing PPO model storage.

## Agent Management Tables

### Agents Table
```sql
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) NOT NULL UNIQUE,           -- AI-generated agent name
    character_name VARCHAR(50) NOT NULL UNIQUE, -- MUD character name
    status VARCHAR(20) NOT NULL DEFAULT 'queued', -- 'queued', 'active', 'dead', 'archived'
    host_id VARCHAR(50),                        -- Which agent_host is running this agent
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    started_at TIMESTAMP,                       -- When agent last started
    died_at TIMESTAMP,                          -- When agent died in MUD
    
    -- MUD Integration
    mud_account_created BOOLEAN DEFAULT FALSE,
    mud_character_class VARCHAR(20),            -- 'warrior', 'mage', 'cleric', 'thief'
    
    -- Performance Tracking  
    survival_time_minutes INTEGER DEFAULT 0,
    deaths_count INTEGER DEFAULT 0,
    level_achieved INTEGER DEFAULT 1,
    
    -- Resource Allocation
    cpu_limit DECIMAL(3,2) DEFAULT 0.5,        -- CPU cores (0.5 = 500m)
    memory_limit_mb INTEGER DEFAULT 512,       -- Memory in MB
    
    CONSTRAINT valid_status CHECK (status IN ('queued', 'active', 'dead', 'archived'))
);

CREATE INDEX idx_agents_status ON agents(status);
CREATE INDEX idx_agents_host ON agents(host_id);
```

### Agent Hosts Table
```sql
CREATE TABLE agent_hosts (
    id VARCHAR(50) PRIMARY KEY,                 -- Container hostname/ID
    status VARCHAR(20) NOT NULL DEFAULT 'active', -- 'active', 'draining', 'offline'
    capacity INTEGER NOT NULL DEFAULT 5,       -- Max agents per host
    current_load INTEGER NOT NULL DEFAULT 0,   -- Current active agents
    
    -- Resource Specs
    total_cpu_cores DECIMAL(4,2) NOT NULL DEFAULT 4.0,
    total_memory_mb INTEGER NOT NULL DEFAULT 4096,
    
    -- Health Check
    last_heartbeat TIMESTAMP DEFAULT NOW(),
    health_status VARCHAR(20) DEFAULT 'healthy', -- 'healthy', 'degraded', 'unhealthy'
    
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    CONSTRAINT valid_host_status CHECK (status IN ('active', 'draining', 'offline')),
    CONSTRAINT valid_health CHECK (health_status IN ('healthy', 'degraded', 'unhealthy'))
);

CREATE INDEX idx_hosts_status ON agent_hosts(status);
CREATE INDEX idx_hosts_capacity ON agent_hosts(capacity, current_load);
```

### Agent Events Table
```sql
CREATE TABLE agent_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,           -- 'birth', 'death', 'level_up', 'action', etc.
    event_data JSONB,                          -- Flexible event details
    reward DECIMAL(6,3),                       -- Associated reward value
    timestamp TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Performance indexes
    unparsed BOOLEAN DEFAULT FALSE             -- Flag for unparsed MUD messages
);

CREATE INDEX idx_events_agent ON agent_events(agent_id, timestamp);
CREATE INDEX idx_events_type ON agent_events(event_type);
CREATE INDEX idx_events_unparsed ON agent_events(unparsed) WHERE unparsed = TRUE;
```

### Agent Queue Operations
```sql
-- Function to get next queued agent (with row locking)
CREATE OR REPLACE FUNCTION get_next_queued_agent(host_id_param VARCHAR(50))
RETURNS UUID AS $$
DECLARE
    agent_uuid UUID;
BEGIN
    SELECT id INTO agent_uuid
    FROM agents 
    WHERE status = 'queued'
    ORDER BY created_at ASC
    FOR UPDATE SKIP LOCKED
    LIMIT 1;
    
    IF agent_uuid IS NOT NULL THEN
        UPDATE agents 
        SET status = 'active', 
            host_id = host_id_param,
            started_at = NOW()
        WHERE id = agent_uuid;
    END IF;
    
    RETURN agent_uuid;
END;
$$ LANGUAGE plpgsql;

-- Function to release agent slot
CREATE OR REPLACE FUNCTION release_agent(agent_uuid UUID)
RETURNS VOID AS $$
BEGIN
    UPDATE agents 
    SET status = 'dead',
        host_id = NULL,
        died_at = NOW()
    WHERE id = agent_uuid;
    
    -- Update host load
    UPDATE agent_hosts 
    SET current_load = current_load - 1
    WHERE id = (SELECT host_id FROM agents WHERE id = agent_uuid);
END;
$$ LANGUAGE plpgsql;
```

## Configuration Tables

### System Configuration
```sql
CREATE TABLE system_config (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Default configuration
INSERT INTO system_config (key, value, description) VALUES
('max_agent_hosts', '10', 'Maximum number of agent host containers'),
('agents_per_host', '5', 'Default agent capacity per host'),
('agent_cpu_limit', '0.5', 'CPU cores per agent'),
('agent_memory_mb', '512', 'Memory MB per agent'),
('population_size', '15', 'Target total agent population'),
('news_analysis_interval_minutes', '5', 'MUD News Network analysis frequency'),
('graph_node_limit', '100', 'Maximum nodes per agent graph'),
('training_cpu_multiplier', '2.0', 'CPU boost during training');
```

## Agent Lifecycle Queries

### Host Registration
```sql
-- Register new agent host
INSERT INTO agent_hosts (id, capacity, total_cpu_cores, total_memory_mb)
VALUES ('agent-host-001', 5, 4.0, 4096)
ON CONFLICT (id) DO UPDATE SET
    last_heartbeat = NOW(),
    health_status = 'healthy';
```

### Agent Distribution
```sql
-- Check available capacity across hosts
SELECT id, (capacity - current_load) as available_slots
FROM agent_hosts 
WHERE status = 'active' AND health_status = 'healthy'
AND current_load < capacity
ORDER BY available_slots DESC;
```

### Population Management
```sql
-- Create new agent when population is low
WITH population_count AS (
    SELECT COUNT(*) as total FROM agents WHERE status IN ('queued', 'active')
),
target_config AS (
    SELECT value::INTEGER as target FROM system_config WHERE key = 'population_size'
)
INSERT INTO agents (name, character_name, mud_character_class)
SELECT 
    'Agent_' || generate_random_uuid()::TEXT,
    'Char_' || generate_random_uuid()::TEXT,
    (ARRAY['warrior', 'mage', 'cleric', 'thief'])[floor(random()*4)+1]
FROM population_count, target_config
WHERE population_count.total < target_config.target;
```

This schema provides clear structure for agent management while keeping PPO model storage flexible and self-speccing.
