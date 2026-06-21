# Agent Process Management

## Agent Process Lifecycle

### Process Creation
- **Trigger**: MUD Manager assigns new agent to available agent host
- **Process**: agent-host spawns isolated agent process with resource limits
- **State**: Load agent data from database (PPO model, semantic state, DSL code)
- **Connection**: Establish telnet connection to MUD server
- **Initialization**: Join MUD world with agent credentials

### Process Execution
- **Main Loop**: Graph-enhanced PPO decision cycle (observe → update graph → decide → act)
- **Graph Management**: Maintain semantic graph across decision cycles
- **PPO Training**: Continuous learning from experience buffer
- **Resource Monitoring**: Continuous CPU/memory tracking
- **State Persistence**: Periodic saves to database (PPO model, semantic graph, experience buffer)
- **Health Checks**: Heartbeat to agent host every 30 seconds

### Process Termination
- **Natural Death**: Agent dies in MUD, process cleanup and database update
- **Resource Violation**: Agent exceeds limits, force termination
- **Host Shutdown**: Graceful migration to another host
- **Crash**: Detect failure, restart on same or different host

## Resource Management

### Per-Agent Limits
```python
resource_limits = {
    "cpu_quota": 20000,        # 20% of one CPU core (cgroup limit)
    "memory_limit": 268435456, # 256MB RAM
    "disk_quota": 100000000,   # 100MB disk space
    "network_rate": 1000,      # 1KB/s network limit
    "file_descriptors": 100    # Max open files
}
```

### Enforcement Mechanisms
- **CPU**: Linux cgroups with quota/period limits
- **Memory**: cgroups memory.limit_in_bytes with OOM killer
- **Disk**: Directory quotas, temp file cleanup
- **Network**: iptables rate limiting per agent process
- **Monitoring**: Resource usage tracked every 10 seconds

### Violation Handling
```python
# Resource abuse detection
if cpu_usage > 25% for 60_seconds:
    throttle_agent(agent_id)
    
if memory_usage > 300MB:
    warn_agent(agent_id)
    
if memory_usage > 400MB:
    terminate_agent(agent_id, reason="memory_violation")
```

## Agent Host Pooling

### Pool Architecture
```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│ Agent Host  │    │ Agent Host  │    │ Agent Host  │
│ 1-10 agents │    │ 1-10 agents │    │ 1-10 agents │
└─────────────┘    └─────────────┘    └─────────────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           │
                ┌─────────────────┐
                │ Agent Database  │
                │ (Central Store) │
                └─────────────────┘
```

### Agent Allocation Algorithm
```python
def allocate_agent_to_host():
    # 1. Query available agent hosts
    available_hosts = get_hosts_with_capacity()
    
    # 2. Get next unassigned agent with row lock
    with database.transaction():
        agent = database.query("""
            SELECT * FROM agents 
            WHERE status = 'pending' AND agent_host_id IS NULL
            ORDER BY created_at ASC
            LIMIT 1
            FOR UPDATE SKIP LOCKED
        """).first()
        
        if agent and available_hosts:
            # 3. Select host with least load
            target_host = min(available_hosts, key=lambda h: h.agent_count)
            
            # 4. Assign agent to host
            agent.agent_host_id = target_host.id
            agent.status = 'assigned'
            database.commit()
            
            # 5. Signal host to start agent
            target_host.start_agent(agent.id)
```

### Load Balancing Strategy
- **Capacity-based**: Prefer hosts with fewer running agents
- **Resource-based**: Consider CPU/memory usage, not just agent count
- **Affinity**: Try to keep replicated agents on different hosts
- **Geographic**: Not applicable for local deployment

## Abandoned Agent Detection

### Detection Methods
```python
# 1. Heartbeat monitoring
if last_heartbeat > 60_seconds_ago:
    mark_agent_abandoned(agent_id)

# 2. Host health checks
if host_unreachable for 30_seconds:
    mark_all_agents_abandoned(host_id)

# 3. Database connection monitoring
if no_database_activity for 5_minutes:
    investigate_agent(agent_id)

# 4. MUD server monitoring
if mud_connection_closed and not_graceful:
    mark_agent_abandoned(agent_id)
```

### Recovery Actions
```python
def recover_abandoned_agent(agent_id):
    # 1. Mark current assignment as failed
    database.update_agent_status(agent_id, 'recovering')
    
    # 2. Find new host with capacity
    new_host = find_available_host()
    
    # 3. Load persisted state
    agent_state = database.load_agent_state(agent_id)
    
    # 4. Restart on new host
    new_host.start_agent(agent_id, agent_state)
    
    # 5. Update assignment
    database.update_agent_host(agent_id, new_host.id)
```

## Agent State Persistence

### Persistent State Components
```python
agent_persistent_state = {
    # Core identity
    "agent_id": UUID,
    "mud_username": str,
    "mud_password": str,
    
    # PPO model state
    "ppo_model_weights": bytes,  # Serialized model
    "training_step": int,
    "experience_buffer": List[Experience],
    
    # Semantic knowledge
    "observations": List[SemanticPredicate],
    "causal_rules": List[CausalRule],
    "priority_settings": Dict[str, float],
    
    # Game state
    "last_known_location": str,
    "last_known_stats": Dict[str, Any],
    "mud_session_id": Optional[str],
    
    # Performance metrics
    "lifetime_xp": int,
    "current_level": int,
    "survival_time": int,
    "fitness_score": float
}
```

### Persistence Schedule
```python
# Save triggers
save_conditions = [
    "every_5_minutes",           # Regular checkpoint
    "before_host_shutdown",      # Graceful migration
    "after_ppo_training_batch",  # Model updates
    "significant_xp_gain",       # Progress milestones
    "agent_death",               # Final state
    "resource_violation_warning" # Emergency save
]
```

### State Recovery Process
```python
def restore_agent_state(agent_id, new_host):
    # 1. Load state from database
    state = database.load_agent_state(agent_id)
    
    # 2. Restore PPO model
    ppo_model = restore_ppo_model(state.ppo_model_weights)
    
    # 3. Restore semantic knowledge
    knowledge_base = restore_knowledge_base(state.observations, state.causal_rules)
    
    # 4. Reconnect to MUD
    mud_connection = establish_mud_connection(state.mud_username, state.mud_password)
    
    # 5. Resume from last known state
    agent_process = AgentProcess(ppo_model, knowledge_base, mud_connection)
    agent_process.resume_from_state(state)
```

## Host Failure Scenarios

### Host Failure Detection
- **Heartbeat timeout**: Host doesn't respond to health checks
- **Resource exhaustion**: Host exceeds capacity limits  
- **Network partition**: Host isolated from database/MUD server
- **Container crash**: Docker container stops unexpectedly

### Failover Process
```python
def handle_host_failure(failed_host_id):
    # 1. Mark host as failed
    database.mark_host_failed(failed_host_id)
    
    # 2. Get all agents on failed host
    affected_agents = database.get_agents_by_host(failed_host_id)
    
    # 3. Distribute agents to remaining hosts
    for agent_id in affected_agents:
        available_host = find_available_host(exclude=[failed_host_id])
        if available_host:
            recover_abandoned_agent(agent_id)
        else:
            # Queue for later if no capacity
            database.queue_agent_for_allocation(agent_id)
```

## Performance Monitoring

### Metrics Collection
```python
metrics_tracked = {
    # Per-host metrics
    "total_agents": int,
    "cpu_usage_percent": float,
    "memory_usage_mb": float,
    "network_throughput": float,
    
    # Per-agent metrics
    "agent_cpu_percent": float,
    "agent_memory_mb": float,
    "ppo_training_time": float,
    "mud_response_latency": float,
    
    # System metrics
    "allocation_success_rate": float,
    "recovery_time_seconds": float,
    "host_failure_rate": float
}
```

### Alerting Thresholds
- **High CPU**: Host >80% CPU for 5 minutes
- **Memory pressure**: Host >90% memory usage
- **Agent failures**: >3 agent crashes per hour per host
- **Recovery delays**: Agent restart takes >60 seconds
