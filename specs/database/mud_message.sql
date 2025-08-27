-- Every line of text received from the MUD server
-- Complete log of all MUD communications for analysis
CREATE TABLE mud_message (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Message source and context
    agent_id UUID NOT NULL REFERENCES agent(id), -- Which agent received this message
    session_id UUID, -- Optional grouping for related messages in one session
    
    -- Message content
    raw_text TEXT NOT NULL, -- Exact text received from MUD (including ANSI codes)
    line_number INTEGER, -- Line number within a batch of messages (0-based)
    
    -- Message metadata
    character_count INTEGER NOT NULL, -- Length of raw_text
    has_ansi_codes BOOLEAN NOT NULL DEFAULT FALSE, -- Contains ANSI escape sequences
    is_empty_line BOOLEAN NOT NULL DEFAULT FALSE, -- Line contains only whitespace
    
    -- Processing status
    processed_at TIMESTAMP, -- When parsing was attempted
    processing_error TEXT, -- Error message if parsing failed
    parsing_coverage_percent DECIMAL(5,2), -- Percentage of text matched by patterns (0-100)
    
    -- Performance tracking
    received_at TIMESTAMP NOT NULL DEFAULT NOW(), -- When message was received from MUD
    latency_ms INTEGER -- Response latency if this was response to agent command
);

-- Indexes for analysis and querying
CREATE INDEX idx_mud_message_agent_time ON mud_message(agent_id, received_at);
CREATE INDEX idx_mud_message_session ON mud_message(session_id, line_number);
CREATE INDEX idx_mud_message_processed ON mud_message(processed_at) WHERE processed_at IS NOT NULL;
CREATE INDEX idx_mud_message_errors ON mud_message(processing_error) WHERE processing_error IS NOT NULL;
CREATE INDEX idx_mud_message_coverage ON mud_message(parsing_coverage_percent);

-- Partial index for recent messages (performance optimization)
CREATE INDEX idx_mud_message_recent ON mud_message(received_at, agent_id) 
WHERE received_at > NOW() - INTERVAL '24 hours';
