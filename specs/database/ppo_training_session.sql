-- Individual PPO training sessions with hyperparameters and outcomes
-- Each row represents one complete training run by an agent
CREATE TABLE ppo_training_session (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Training context
    agent_id UUID NOT NULL REFERENCES agent(id), -- Which agent performed this training
    session_trigger VARCHAR(50) NOT NULL, -- What triggered training: agent_choice, scheduled, manual
    
    -- Training parameters used
    learning_rate DECIMAL(8,6) NOT NULL, -- Learning rate used for this session
    batch_size INTEGER NOT NULL, -- Batch size used
    ppo_epochs INTEGER NOT NULL, -- Number of PPO epochs
    clip_range DECIMAL(4,3) NOT NULL, -- PPO clipping range
    
    -- Experience data
    experience_count INTEGER NOT NULL, -- Number of experience tuples used
    buffer_size_before INTEGER NOT NULL, -- Experience buffer size before training
    buffer_size_after INTEGER NOT NULL, -- Experience buffer size after training
    
    -- Training outcomes
    policy_loss DECIMAL(10,6), -- Final policy loss
    value_loss DECIMAL(10,6), -- Final value function loss
    entropy_loss DECIMAL(10,6), -- Entropy loss for exploration
    total_loss DECIMAL(10,6), -- Combined loss
    
    -- Performance metrics
    gradient_norm DECIMAL(10,6), -- Gradient norm (for monitoring training stability)
    kl_divergence DECIMAL(10,6), -- KL divergence between old and new policy
    explained_variance DECIMAL(6,4), -- How well value function explains returns
    
    -- Resource usage
    training_duration_seconds DECIMAL(8,3) NOT NULL, -- How long training took
    cpu_usage_percent DECIMAL(5,2), -- Average CPU usage during training
    memory_usage_mb INTEGER, -- Peak memory usage during training
    
    -- Training status
    completed_successfully BOOLEAN NOT NULL DEFAULT FALSE, -- Training completed without errors
    error_message TEXT, -- Error details if training failed
    interrupted BOOLEAN NOT NULL DEFAULT FALSE, -- Training was forcibly stopped
    
    -- Timestamps
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP -- When training finished (successfully or not)
);

-- Indexes for training analysis
CREATE INDEX idx_ppo_training_agent_time ON ppo_training_session(agent_id, started_at);
CREATE INDEX idx_ppo_training_trigger ON ppo_training_session(session_trigger);
CREATE INDEX idx_ppo_training_success ON ppo_training_session(completed_successfully);
CREATE INDEX idx_ppo_training_duration ON ppo_training_session(training_duration_seconds);
CREATE INDEX idx_ppo_training_recent ON ppo_training_session(completed_at) WHERE completed_at > NOW() - INTERVAL '7 days';
