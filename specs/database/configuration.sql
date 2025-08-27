-- System-wide configuration parameters and hyperparameters
-- Single source of truth for all configurable values
CREATE TABLE configuration (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Configuration key (hierarchical dot notation)
    config_key VARCHAR(200) NOT NULL UNIQUE, -- e.g. "graph_ppo.learning_rate", "resource.agent_cpu_base"
    
    -- Configuration value and metadata
    config_value TEXT NOT NULL, -- JSON string for complex values, plain text for simple ones
    value_type VARCHAR(20) NOT NULL DEFAULT 'string', -- string, integer, float, boolean, json
    description TEXT, -- Human-readable description of what this controls
    
    -- Validation and constraints
    min_value DECIMAL(10,4), -- For numeric values, minimum allowed
    max_value DECIMAL(10,4), -- For numeric values, maximum allowed
    allowed_values TEXT[], -- For enums, array of allowed string values
    
    -- Change tracking
    is_default BOOLEAN NOT NULL DEFAULT TRUE, -- True if this is the default value
    requires_restart BOOLEAN NOT NULL DEFAULT FALSE, -- True if changing requires system restart
    last_changed_by VARCHAR(100), -- Who/what changed this value
    
    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Common configuration categories for quick access
CREATE INDEX idx_configuration_category ON configuration(substring(config_key from '^[^.]+'));
CREATE INDEX idx_configuration_type ON configuration(value_type);
CREATE INDEX idx_configuration_changed ON configuration(updated_at);

-- Insert default configuration values
INSERT INTO configuration (config_key, config_value, value_type, description, min_value, max_value) VALUES 
-- Graph-PPO hyperparameters
('graph_ppo.learning_rate', '0.0003', 'float', 'PPO learning rate', 0.0001, 0.01),
('graph_ppo.discount_factor', '0.99', 'float', 'Reward discount factor (gamma)', 0.9, 0.999),
('graph_ppo.clip_range', '0.2', 'float', 'PPO clipping range', 0.1, 0.5),
('graph_ppo.batch_size', '64', 'integer', 'Training batch size', 16, 256),
('graph_ppo.ppo_epochs', '4', 'integer', 'PPO training epochs per update', 1, 10),

-- Resource defaults
('resource.agent_cpu_base', '0.5', 'float', 'Base CPU allocation per agent (cores)', 0.1, 2.0),
('resource.agent_memory', '512', 'integer', 'Memory allocation per agent (MB)', 256, 2048),
('resource.training_cpu_multiplier', '2.0', 'float', 'CPU multiplier during training', 1.5, 4.0),

-- Population management
('population.target_count', '15', 'integer', 'Target agent population', 1, 100),
('population.buffer_count', '3', 'integer', 'Extra queued agents to maintain', 1, 10),

-- Training control
('training.max_duration_seconds', '30', 'integer', 'Maximum training session duration', 10, 300),
('training.cooldown_seconds', '10', 'integer', 'Cooldown between training sessions', 5, 60),

-- MUD integration
('mud.host', 'localhost', 'string', 'MUD server hostname'),
('mud.port', '4000', 'integer', 'MUD server port', 1000, 65535),
('mud.response_timeout', '5.0', 'float', 'MUD response timeout (seconds)', 1.0, 30.0),

-- News network
('mnn.analysis_interval_minutes', '5', 'integer', 'Minutes between MUD News analyses', 1, 60),
('mnn.claude_model', 'claude-3-haiku-20240307', 'string', 'Claude model for news generation'),

-- System limits
('system.max_agents_per_host', '5', 'integer', 'Maximum agents per host', 1, 20),
('system.health_check_interval', '30', 'integer', 'Health check interval (seconds)', 10, 300);

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_configuration_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_configuration_updated_at
    BEFORE UPDATE ON configuration
    FOR EACH ROW
    EXECUTE FUNCTION update_configuration_timestamp();
