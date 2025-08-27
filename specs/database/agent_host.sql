-- Physical hosts that run agent Docker containers
-- Tracks resource capacity and current utilization
CREATE TABLE agent_host (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Host identification
    hostname VARCHAR(255) NOT NULL UNIQUE, -- Network hostname or IP
    docker_endpoint VARCHAR(500) NOT NULL, -- Docker API endpoint (e.g. tcp://host:2376)
    
    -- Resource capacity
    total_cpu DECIMAL(5,3) NOT NULL, -- Total CPU cores available (e.g. 4.000)
    total_memory INTEGER NOT NULL, -- Total memory in MB
    max_agent_capacity INTEGER NOT NULL DEFAULT 5, -- Maximum agents this host should run
    
    -- Current utilization (calculated from agent allocations)
    allocated_cpu DECIMAL(5,3) NOT NULL DEFAULT 0.000, -- Currently allocated CPU cores
    allocated_memory INTEGER NOT NULL DEFAULT 0, -- Currently allocated memory in MB
    current_agent_count INTEGER NOT NULL DEFAULT 0, -- Number of agents currently on this host
    
    -- Health monitoring
    is_healthy BOOLEAN NOT NULL DEFAULT TRUE, -- Overall host health status
    last_health_check TIMESTAMP, -- Last successful health check
    consecutive_health_failures INTEGER NOT NULL DEFAULT 0, -- Failed health checks in a row
    
    -- Availability
    is_available BOOLEAN NOT NULL DEFAULT TRUE, -- Available for new agent assignments
    maintenance_mode BOOLEAN NOT NULL DEFAULT FALSE, -- Temporarily unavailable for maintenance
    
    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes for host selection and monitoring
CREATE INDEX idx_agent_host_available ON agent_host(is_available, is_healthy) WHERE is_available = TRUE AND is_healthy = TRUE;
CREATE INDEX idx_agent_host_health ON agent_host(last_health_check);
CREATE INDEX idx_agent_host_capacity ON agent_host(current_agent_count, max_agent_capacity);

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_agent_host_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_agent_host_updated_at
    BEFORE UPDATE ON agent_host
    FOR EACH ROW
    EXECUTE FUNCTION update_agent_host_timestamp();
