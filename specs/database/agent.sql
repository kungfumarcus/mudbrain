-- Core agent registry with lifecycle management and resource tracking
-- Each row represents one Graph-PPO agent instance
CREATE TABLE agent (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Basic identification
    agent_name VARCHAR(100) NOT NULL UNIQUE, -- Human-readable name (e.g. "Thorgrim the Bold")
    agent_type VARCHAR(50) NOT NULL DEFAULT 'graph_ppo', -- Agent implementation type
    
    -- Lifecycle management
    status VARCHAR(20) NOT NULL DEFAULT 'queued', -- queued, active, dead, training, restarting
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    activated_at TIMESTAMP, -- When agent became active in MUD
    last_seen_at TIMESTAMP, -- Last successful health check or action
    
    -- Death and restart tracking
    death_count INTEGER NOT NULL DEFAULT 0, -- Total number of deaths
    last_death_at TIMESTAMP, -- Most recent death timestamp
    last_death_cause VARCHAR(100), -- combat, starvation, drowning, etc.
    restart_count INTEGER NOT NULL DEFAULT 0, -- Total number of restarts
    last_restart_at TIMESTAMP, -- Most recent restart attempt
    consecutive_quick_deaths INTEGER NOT NULL DEFAULT 0, -- Deaths under 2 minutes
    
    -- Host assignment
    host_id UUID REFERENCES agent_host(id), -- Which physical host runs this agent
    assigned_at TIMESTAMP, -- When assigned to current host
    
    -- Resource usage (tracked in real-time)
    cpu_allocated DECIMAL(5,3) NOT NULL DEFAULT 0.500, -- CPU cores allocated (e.g. 0.500 = 500m)
    memory_allocated INTEGER NOT NULL DEFAULT 512, -- Memory in MB
    is_training BOOLEAN NOT NULL DEFAULT FALSE, -- Currently in training mode (uses more CPU)
    
    -- Performance tracking
    total_survival_time INTEGER NOT NULL DEFAULT 0, -- Total seconds survived across all sessions
    longest_survival_time INTEGER NOT NULL DEFAULT 0, -- Longest single session in seconds
    average_actions_per_minute DECIMAL(5,2) NOT NULL DEFAULT 0.0, -- Activity level metric
    
    -- Configuration overrides (if different from system defaults)
    config_overrides JSONB, -- Agent-specific hyperparameter overrides
    
    -- Timestamps
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_agent_status ON agent(status);
CREATE INDEX idx_agent_host ON agent(host_id);
CREATE INDEX idx_agent_last_seen ON agent(last_seen_at);
CREATE INDEX idx_agent_training ON agent(is_training) WHERE is_training = TRUE;

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_agent_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_agent_updated_at
    BEFORE UPDATE ON agent
    FOR EACH ROW
    EXECUTE FUNCTION update_agent_timestamp();
