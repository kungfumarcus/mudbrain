-- Every action selected by agent policy network
-- Complete log of agent decision-making for analysis and training
CREATE TABLE agent_action (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Action source
    agent_id UUID NOT NULL REFERENCES agent(id), -- Which agent selected this action
    session_id UUID, -- Optional grouping for actions in same MUD session
    
    -- Action selection
    action_dsl JSONB NOT NULL, -- Semantic action in DSL format: {"move": ["north", "me"]}
    mud_command TEXT NOT NULL, -- Generated MUD command sent: "north"
    
    -- Context and timing
    selected_at TIMESTAMP NOT NULL DEFAULT NOW(), -- When action was selected
    sent_at TIMESTAMP, -- When command was sent to MUD (may differ due to queuing)
    
    -- Action metadata
    action_category VARCHAR(50), -- Derived category: movement, combat, communication, etc.
    is_training_action BOOLEAN NOT NULL DEFAULT FALSE, -- True if action was "train" meta-action
    
    -- Response tracking
    response_received_at TIMESTAMP, -- When MUD responded to this action
    response_latency_ms INTEGER, -- Time from sent_at to response_received_at
    
    -- Success/failure tracking (populated later based on MUD response analysis)
    action_successful BOOLEAN, -- Whether action appeared to succeed
    failure_reason VARCHAR(200), -- Why action failed (if applicable)
    
    -- Sequence tracking
    sequence_number INTEGER -- Sequential number within agent's session
);

-- Indexes for analysis and querying
CREATE INDEX idx_agent_action_agent_time ON agent_action(agent_id, selected_at);
CREATE INDEX idx_agent_action_session ON agent_action(session_id, sequence_number);
CREATE INDEX idx_agent_action_category ON agent_action(action_category);
CREATE INDEX idx_agent_action_training ON agent_action(is_training_action) WHERE is_training_action = TRUE;
CREATE INDEX idx_agent_action_success ON agent_action(action_successful) WHERE action_successful IS NOT NULL;

-- GIN index for efficient DSL queries
CREATE INDEX idx_agent_action_dsl ON agent_action USING GIN (action_dsl);

-- Partial index for recent actions (performance optimization)
CREATE INDEX idx_agent_action_recent ON agent_action(selected_at, agent_id) 
WHERE selected_at > NOW() - INTERVAL '24 hours';
