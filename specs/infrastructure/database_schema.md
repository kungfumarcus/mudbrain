# Database Schema Specification

## MVP Requirements
Basic tables needed for initial system operation.

## Agent Database (Single PostgreSQL Instance)
```sql
-- Agent MUD accounts
CREATE TABLE agents (
    id UUID PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'active',
    agent_host_id VARCHAR(50),
    
    -- Fitness tracking
    current_level INTEGER DEFAULT 1,
    current_gold INTEGER DEFAULT 0,
    total_survival_time INTEGER DEFAULT 0, -- seconds alive
    current_rank INTEGER,
    fitness_score FLOAT DEFAULT 0.0,
    
    -- Replication tracking
    parent_agent_id UUID REFERENCES agents(id),
    generation INTEGER DEFAULT 0,
    
    created_at TIMESTAMP DEFAULT NOW(),
    last_death_at TIMESTAMP
);

-- Agent assignments to hosts
CREATE TABLE agent_assignments (
    agent_id UUID REFERENCES agents(id),
    host_id VARCHAR(50) NOT NULL,
    assigned_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (agent_id, host_id)
);

-- PPO training metrics
CREATE TABLE training_metrics (
    id UUID PRIMARY KEY,
    agent_id UUID NOT NULL,
    episode INTEGER,
    reward FLOAT,
    steps INTEGER,
    model_version INTEGER,
    recorded_at TIMESTAMP DEFAULT NOW()
);

-- Fitness rankings (updated periodically)
CREATE TABLE fitness_rankings (
    rank_date DATE DEFAULT CURRENT_DATE,
    agent_id UUID REFERENCES agents(id),
    rank_position INTEGER,
    fitness_score FLOAT,
    level INTEGER,
    gold INTEGER,
    survival_time INTEGER,
    PRIMARY KEY (rank_date, agent_id)
);
```

## Key Relationships
- `agents` stores MUD account credentials and fitness data
- `agent_assignments` tracks which host runs each agent
- `training_metrics` tracks PPO learning progress
- `fitness_rankings` enables rank-weighted selection
