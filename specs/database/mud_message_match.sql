-- Pattern matches and unmatched text portions for each MUD message
-- Unified table handling both successful pattern matches and unmatched text
CREATE TABLE mud_message_match (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Reference to source message
    message_id UUID NOT NULL REFERENCES mud_message(id) ON DELETE CASCADE,
    
    -- Pattern information (NULL for unmatched text)
    pattern_name VARCHAR(100), -- Name of regex pattern that matched (NULL = unmatched)
    regex_pattern TEXT, -- Actual regex used (NULL = unmatched)
    
    -- Text positioning
    match_start INTEGER NOT NULL, -- Character position where match/unmatched text starts
    match_end INTEGER NOT NULL, -- Character position where match/unmatched text ends
    matched_text TEXT NOT NULL, -- The actual text (matched or unmatched portion)
    
    -- Pattern match data (NULL for unmatched text)
    capture_groups JSONB, -- Regex capture groups as JSON array
    
    -- Semantic event data (NULL for unmatched text or unparseable matches)
    event_type VARCHAR(50), -- Type of semantic event created (combat, movement, etc.)
    event_data JSONB, -- Structured event data
    
    -- Unmatched text analysis (NULL for successful matches)
    potential_pattern_type VARCHAR(50), -- Guessed category: combat, movement, communication, etc.
    
    -- Resolution tracking for unmatched text
    resolved BOOLEAN NOT NULL DEFAULT FALSE, -- True when unmatched text gets a pattern
    resolved_pattern VARCHAR(100), -- Pattern name that eventually matched this text
    resolved_at TIMESTAMP, -- When resolution occurred
    
    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes for pattern analysis
CREATE INDEX idx_mud_message_match_message ON mud_message_match(message_id);
CREATE INDEX idx_mud_message_match_pattern ON mud_message_match(pattern_name) WHERE pattern_name IS NOT NULL;
CREATE INDEX idx_mud_message_match_unmatched ON mud_message_match(pattern_name) WHERE pattern_name IS NULL;
CREATE INDEX idx_mud_message_match_event_type ON mud_message_match(event_type) WHERE event_type IS NOT NULL;
CREATE INDEX idx_mud_message_match_unresolved ON mud_message_match(resolved, potential_pattern_type) WHERE resolved = FALSE;

-- Partial index for recent matches (performance optimization)
CREATE INDEX idx_mud_message_match_recent ON mud_message_match(created_at, pattern_name) 
WHERE created_at > NOW() - INTERVAL '24 hours';
