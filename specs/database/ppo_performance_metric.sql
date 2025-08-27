-- Agent performance measurements over time
-- Track learning progress and system health metrics
CREATE TABLE ppo_performance_metric (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Measurement context
    agent_id UUID NOT NULL REFERENCES agent(id), -- Which agent this measures
    metric_type VARCHAR(50) NOT NULL, -- Type of metric: survival, reward, action_diversity, etc.
    measurement_window_minutes INTEGER NOT NULL, -- Time window for measurement (e.g. 60 = last hour)
    
    -- Metric value and metadata
    metric_value DECIMAL(10,4) NOT NULL, -- The measured value
    metric_unit VARCHAR(20), -- Unit of measurement (seconds, count, percentage, etc.)
    sample_count INTEGER, -- Number of data points used to compute metric
    
    -- Statistical information
    min_value DECIMAL(10,4), -- Minimum value in measurement window
    max_value DECIMAL(10,4), -- Maximum value in measurement window
    std_deviation DECIMAL(10,4), -- Standard deviation of values
    
    -- Context information
    session_count INTEGER, -- Number of MUD sessions included in measurement
    episode_count INTEGER, -- Number of episodes included (if applicable)
    
    -- Performance indicators
    improvement_over_previous DECIMAL(8,4), -- Percentage change from previous measurement
    is_baseline BOOLEAN NOT NULL DEFAULT FALSE, -- True if this establishes a performance baseline
    
    -- Measurement details
    measured_at TIMESTAMP NOT NULL DEFAULT NOW(), -- When measurement was taken
    measurement_period_start TIMESTAMP NOT NULL, -- Start of measurement window
    measurement_period_end TIMESTAMP NOT NULL -- End of measurement window
);

-- Indexes for performance tracking
CREATE INDEX idx_ppo_performance_agent_type_time ON ppo_performance_metric(agent_id, metric_type, measured_at);
CREATE INDEX idx_ppo_performance_type ON ppo_performance_metric(metric_type);
CREATE INDEX idx_ppo_performance_baseline ON ppo_performance_metric(is_baseline) WHERE is_baseline = TRUE;
CREATE INDEX idx_ppo_performance_recent ON ppo_performance_metric(measured_at) WHERE measured_at > NOW() - INTERVAL '7 days';

-- Insert common metric types for reference
INSERT INTO ppo_performance_metric (agent_id, metric_type, measurement_window_minutes, metric_value, metric_unit, measured_at)
SELECT 
    '00000000-0000-0000-0000-000000000000'::UUID, -- Placeholder agent ID
    metric_type,
    60, -- 1 hour window
    0.0, -- Placeholder value
    unit,
    NOW() - INTERVAL '1 year' -- Old timestamp so it doesn't interfere
FROM (VALUES 
    ('survival_time_avg', 'seconds'),
    ('survival_time_max', 'seconds'),
    ('action_diversity', 'entropy_bits'),
    ('actions_per_minute', 'count'),
    ('reward_rate', 'points_per_minute'),
    ('death_rate', 'deaths_per_hour'),
    ('training_frequency', 'sessions_per_hour'),
    ('response_latency_avg', 'milliseconds'),
    ('success_rate', 'percentage')
) AS metrics(metric_type, unit);
