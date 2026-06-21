# Resource Allocation & Configuration

## Agent Resource Limits (Configurable Defaults)

### Per-Agent Allocation
```yaml
# Default resource limits per agent
agent_resources:
  cpu_limit: "500m"          # 0.5 CPU cores
  memory_limit: "512Mi"      # 512 MB RAM
  training_cpu_boost: "2x"   # 1.0 CPU cores during training
  training_timeout: "30s"    # Max training duration per session
  
  # Graph limits
  max_graph_nodes: 100       # Maximum nodes per agent graph
  max_graph_edges: 200       # Maximum edges per agent graph
  neo4j_query_timeout: "5s"  # Database query timeout
```

### Agent Host Capacity
```yaml
# Default agent host configuration
agent_host:
  default_capacity: 5        # Agents per container
  cpu_cores: 4.0            # Total CPU cores available
  memory_gb: 4              # Total memory available
  
  # Health check
  health_check_interval: "30s"
  health_endpoint: "/health"
  unhealthy_threshold: 3     # Failed checks before restart
```

### System-Wide Limits
```yaml
# System configuration
system:
  max_agent_hosts: 10        # Maximum host containers
  target_population: 15      # Desired agent count
  queue_buffer: 5           # Extra queued agents
  
  # Performance
  mud_response_timeout: "10s"
  database_connection_pool: 20
  sentence_transformer_batch: 32
```

## Graph-PPO Hyperparameters (Initial Estimates)

### PPO Configuration
```yaml
# Graph-PPO hyperparameters (starting values)
graph_ppo:
  # Core PPO parameters
  learning_rate: 3e-4
  discount_factor: 0.99
  gae_lambda: 0.95
  clip_range: 0.2
  entropy_coef: 0.01
  value_coef: 0.5
  
  # Training parameters
  batch_size: 64
  minibatch_size: 16
  ppo_epochs: 4
  max_grad_norm: 0.5
  
  # Graph network architecture
  hidden_dim: 128
  num_conv_layers: 2
  dropout: 0.1
  activation: "relu"
  
  # Action space
  num_actions: 10           # Will expand based on MUD discovery
```

### Sentence Transformer Configuration
```yaml
# Semantic processing
sentence_transformer:
  model: "all-MiniLM-L6-v2"  # 384-dimensional embeddings
  device: "cuda"             # GPU if available, CPU fallback
  batch_size: 32             # Batch embedding generation
  max_sequence_length: 256   # Truncate long MUD messages
```

## Agent Distribution Algorithm

### Simple Queue Processing
```python
def assign_agents_to_hosts():
    """
    Simple agent distribution:
    1. Get hosts with available capacity
    2. Get queued agents
    3. Assign using database row locking
    """
    
    available_hosts = get_hosts_with_capacity()
    
    for host in available_hosts:
        available_slots = host.capacity - host.current_load
        
        for _ in range(available_slots):
            # Database handles concurrency with row locking
            agent_id = get_next_queued_agent(host.id)
            if agent_id:
                start_agent_on_host(agent_id, host.id)
            else:
                break  # No more queued agents
```

### Host Scaling Logic
```python
def check_scaling_needs():
    """
    Spin up new hosts when all current hosts are full
    """
    active_hosts = get_active_hosts()
    total_capacity = sum(host.capacity for host in active_hosts)
    total_load = sum(host.current_load for host in active_hosts)
    queued_agents = count_queued_agents()
    
    # Need new host if: all hosts full AND agents waiting
    if total_load >= total_capacity and queued_agents > 0:
        max_hosts = get_config('max_agent_hosts')
        if len(active_hosts) < max_hosts:
            spawn_new_agent_host()
```

## Health Check Implementation

### Container Health Endpoints
```python
# Each service implements /health endpoint
@app.get("/health")
def health_check():
    checks = {
        "database": check_database_connection(),
        "mud_connection": check_mud_server(),
        "neo4j": check_graph_database(),
        "active_agents": len(get_active_agents()),
        "memory_usage": get_memory_usage(),
        "cpu_usage": get_cpu_usage()
    }
    
    status = "healthy" if all(checks.values()) else "unhealthy"
    return {"status": status, "checks": checks}
```

### Docker Health Check Configuration
```dockerfile
# In agent-host Dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
```

## MUD Configuration Questions

Since you mentioned "simplest out of the box" ROM configuration, I need to know:

1. **ROM Installation**: Do you have a specific ROM 2.4b6 setup guide, or should I research the standard installation?

2. **Area Files**: Which ROM areas should be enabled? (Standard fantasy areas like Midgaard, or specific sets?)

3. **Character Classes**: Should all 4 classes (warrior, mage, cleric, thief) be available, or focus on specific ones?

4. **Game Settings**: Any specific ROM configuration for:
   - Starting level/equipment
   - Death penalties 
   - Player vs Player settings
   - Automated processes (weather, economy, etc.)

5. **MUD Database**: Does ROM 2.4b6 use flat files or a database for persistence? How do we handle MUD state persistence?

For account creation via telnet, I assume we:
1. Connect to MUD telnet port
2. Go through character creation process
3. Save account credentials in our agent management database
4. Use those credentials for agent connections

Is this the right approach for automated account creation?
