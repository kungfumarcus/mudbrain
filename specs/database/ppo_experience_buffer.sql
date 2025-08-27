-- State-action-reward tuples for PPO training
-- Experience replay buffer data for reinforcement learning
CREATE TABLE ppo_experience_buffer (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Experience context
    agent_id UUID NOT NULL REFERENCES agent(id), -- Which agent generated this experience
    session_id UUID, -- Optional grouping for experiences in same episode
    
    -- PPO experience tuple
    state_representation JSONB NOT NULL, -- Graph state when action was taken
    action_taken JSONB NOT NULL, -- Action selected (same format as agent_action.action_dsl)
    reward_received DECIMAL(10,4) NOT NULL, -- Immediate reward for this action
    next_state_representation JSONB, -- Graph state after action (NULL if terminal)
    
    -- PPO-specific data
    action_log_probability DECIMAL(15,10) NOT NULL, -- Log prob of action under policy
    value_estimate DECIMAL(10,4) NOT NULL, -- Value function estimate for state
    advantage_estimate DECIMAL(10,4), -- GAE advantage estimate (computed later)
    return_estimate DECIMAL(10,4), -- Discounted return estimate
    
    -- Episode information
    is_terminal BOOLEAN NOT NULL DEFAULT FALSE, -- True if this was final state of episode
    episode_step INTEGER NOT NULL, -- Step number within episode
    
    -- Training status
    used_in_training BOOLEAN NOT NULL DEFAULT FALSE, -- Has been used for training
    training_session_id UUID REFERENCES ppo_training_session(id), -- Which training used this
    
    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(), -- When experience was generated
    used_at TIMESTAMP -- When experience was used for training
);

-- Indexes for training and analysis
CREATE INDEX idx_ppo_experience_agent_time ON ppo_experience_buffer(agent_id, created_at);
CREATE INDEX idx_ppo_experience_session ON ppo_experience_buffer(session_id, episode_step);
CREATE INDEX idx_ppo_experience_unused ON ppo_experience_buffer(used_in_training, agent_id) WHERE used_in_training = FALSE;
CREATE INDEX idx_ppo_experience_training ON ppo_experience_buffer(training_session_id) WHERE training_session_id IS NOT NULL;
CREATE INDEX idx_ppo_experience_terminal ON ppo_experience_buffer(is_terminal) WHERE is_terminal = TRUE;

-- GIN indexes for efficient JSONB queries
CREATE INDEX idx_ppo_experience_state ON ppo_experience_buffer USING GIN (state_representation);
CREATE INDEX idx_ppo_experience_action ON ppo_experience_buffer USING GIN (action_taken);

-- Partial index for recent unused experiences (training queue)
CREATE INDEX idx_ppo_experience_training_queue ON ppo_experience_buffer(agent_id, created_at) 
WHERE used_in_training = FALSE AND created_at > NOW() - INTERVAL '24 hours';
