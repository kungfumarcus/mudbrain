# Docker Infrastructure Specification

## Overview
Docker Compose setup for AI agent competition environment with resource management and scaling.

## Hardware Baseline
Dell Precision 5690:
- **CPU**: Intel Core Ultra 9 185H (16 cores, 22 logical processors)
- **RAM**: 64GB total
- **Target**: 100 concurrent agents

## Dynamic Scaling with Load Balancing

### Docker Swarm Configuration
```yaml
version: '3.8'

services:
  # Agent Host Service (scalable)
  agent-host:
    build: ./agent-host
    deploy:
      replicas: 8
      update_config:
        parallelism: 2
        delay: 10s
      restart_policy:
        condition: on-failure
      resources:
        limits:
          cpus: '2.0'
          memory: 3.5G
        reservations:
          cpus: '1.5'
          memory: 3G
    environment:
      - MAX_AGENTS=13
      - AGENT_DB_URL=postgresql://agent_user:agent_pass@agent-db:5432/agents
      - MUD_SERVER=mud-server:4000
    networks:
      - mud-network

  # Load Balancer for Agent Assignment
  agent-balancer:
    image: nginx:alpine
    ports:
      - "8080:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - agent-host
    networks:
      - mud-network
```

### Auto-Scaling Logic
```python
class AgentHostScaler:
    def check_capacity(self):
        total_agents = get_active_agent_count()
        total_capacity = get_host_count() * 13
        utilization = total_agents / total_capacity
        
        if utilization > 0.8:  # 80% full
            self.scale_up()
        elif utilization < 0.3:  # 30% full
            self.scale_down()
    
    def scale_up(self):
        # Add new agent host if CPU/RAM available
        if self.has_spare_resources():
            docker.service.scale("agent-host", replicas=self.current_replicas + 1)
    
    def scale_down(self):
        # Remove agent host (graceful migration)
        if self.current_replicas > 4:  # Minimum 4 hosts
            self.migrate_agents_from_host(target_host)
            docker.service.scale("agent-host", replicas=self.current_replicas - 1)
```

networks:
  mud-network:
    driver: bridge

volumes:
  mud-data:
  agent-db-data:
  mud-db-data:
```

## Resource Allocation Summary

### Total Resource Usage
```yaml
Agent Hosts (8 instances):
  - 2.0 CPU cores each (16 total)
  - 3.5GB RAM each (28GB total)
  - 13 agents per host (104 total)

MUD Server:
  - 2.0 CPU cores
  - 2GB RAM

Databases (2x):
  - 1.5 CPU cores each (3 total)
  - 3GB RAM each (6GB total)

MUD Manager:
  - 1.0 CPU core
  - 1GB RAM

Total Usage:
  - CPU: 22 cores (100% utilization)
  - RAM: 37GB (92% utilization)
```
### Current Capacity (104 agents)
- 8 agent hosts × 13 agents = 104 agents max

### Growth Path (200+ agents)
- Add more physical machines
- Use Docker Swarm for multi-host orchestration
- Implement agent queuing when hosts are full

## Implementation Commands

### Initial Setup
```bash
# Clone repository
git clone <repo> mudbrain
cd mudbrain

# Build all services
docker-compose build

# Start infrastructure
docker-compose up -d

# Scale agent hosts if needed
docker-compose up --scale agent-host=8
```

### Monitoring
```bash
# Check resource usage
docker stats

# Monitor specific service
docker logs -f mud-manager

# Database health
docker exec agent-db pg_isready
```

### Maintenance
```bash
# Restart crashed services
docker-compose restart agent-host-3

# Update single service
docker-compose build agent-host
docker-compose up -d agent-host

# Backup databases
docker exec agent-db pg_dump agents > backup.sql
```
