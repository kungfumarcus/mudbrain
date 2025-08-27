# Population Distribution and Host Management

## Simple Agent Distribution Algorithm

### Host Selection Strategy
```python
class SimpleHostSelector:
    """Simple algorithm for distributing agents across hosts"""
    
    def __init__(self):
        self.selection_strategy = "least_loaded"  # Simple and effective
        
    def select_host_for_agent(self, available_hosts, agent_requirements=None):
        """Select the best host for a new agent"""
        
        if not available_hosts:
            return None, "No hosts available"
        
        # Filter hosts by availability
        viable_hosts = [host for host in available_hosts 
                       if self._can_host_agent(host, agent_requirements)]
        
        if not viable_hosts:
            return None, "No viable hosts available"
        
        # Simple least-loaded selection
        selected_host = min(viable_hosts, key=lambda h: h.current_agent_count)
        
        return selected_host, "Selected least loaded host"
    
    def _can_host_agent(self, host, agent_requirements=None):
        """Check if host can accommodate a new agent"""
        
        # Basic capacity check
        if host.current_agent_count >= host.max_agent_capacity:
            return False
        
        # Resource availability check
        agent_cpu = agent_requirements.get('cpu', 0.5) if agent_requirements else 0.5
        agent_memory = agent_requirements.get('memory', 512) if agent_requirements else 512
        
        available_cpu = host.total_cpu - host.allocated_cpu
        available_memory = host.total_memory - host.allocated_memory
        
        if available_cpu < agent_cpu or available_memory < agent_memory:
            return False
        
        # Host health check
        if not host.is_healthy:
            return False
        
        return True

class HostResourceTracker:
    """Track resource usage across agent hosts"""
    
    def __init__(self):
        self.hosts = {}  # host_id -> HostInfo
        
    def update_host_status(self, host_id, host_info):
        """Update host resource information"""
        self.hosts[host_id] = HostInfo(
            host_id=host_id,
            total_cpu=host_info['total_cpu'],
            total_memory=host_info['total_memory'],
            allocated_cpu=host_info['allocated_cpu'],
            allocated_memory=host_info['allocated_memory'],
            current_agent_count=host_info['current_agent_count'],
            max_agent_capacity=host_info['max_agent_capacity'],
            is_healthy=host_info['is_healthy'],
            last_updated=time.time()
        )
    
    def get_available_hosts(self):
        """Get list of healthy hosts with capacity"""
        now = time.time()
        available = []
        
        for host in self.hosts.values():
            # Check if host info is recent (within 60 seconds)
            if now - host.last_updated > 60:
                continue  # Stale data
            
            if host.is_healthy and host.current_agent_count < host.max_agent_capacity:
                available.append(host)
        
        return available
    
    def allocate_agent_to_host(self, host_id, agent_cpu=0.5, agent_memory=512):
        """Allocate resources for new agent on host"""
        if host_id not in self.hosts:
            return False, "Host not found"
        
        host = self.hosts[host_id]
        
        # Check capacity
        if host.current_agent_count >= host.max_agent_capacity:
            return False, "Host at capacity"
        
        # Check resources
        available_cpu = host.total_cpu - host.allocated_cpu
        available_memory = host.total_memory - host.allocated_memory
        
        if available_cpu < agent_cpu or available_memory < agent_memory:
            return False, "Insufficient resources"
        
        # Allocate resources
        host.allocated_cpu += agent_cpu
        host.allocated_memory += agent_memory
        host.current_agent_count += 1
        
        return True, "Resources allocated"

@dataclass
class HostInfo:
    host_id: str
    total_cpu: float
    total_memory: int  # MB
    allocated_cpu: float
    allocated_memory: int  # MB
    current_agent_count: int
    max_agent_capacity: int
    is_healthy: bool
    last_updated: float
```

## Host Health Monitoring

### Health Check Implementation
```python
class HostHealthMonitor:
    """Monitor health of agent hosts"""
    
    def __init__(self):
        self.health_check_interval = 30  # seconds
        self.health_timeout = 10  # seconds
        self.unhealthy_threshold = 3  # consecutive failures
        self.host_health_status = {}
        
    def monitor_host_health(self):
        """Continuously monitor all host health"""
        while True:
            try:
                hosts = self.get_all_hosts()
                
                for host in hosts:
                    health_status = self._check_host_health(host)
                    self._update_host_health_status(host.host_id, health_status)
                
                time.sleep(self.health_check_interval)
                
            except Exception as e:
                log_error(f"Host health monitoring error: {e}")
                time.sleep(60)  # Back off on error
    
    def _check_host_health(self, host):
        """Check individual host health"""
        health_checks = {
            'ping': self._ping_host(host),
            'docker': self._check_docker_service(host),
            'resources': self._check_resource_availability(host),
            'agents': self._check_agent_health(host)
        }
        
        # Overall health - all checks must pass
        overall_healthy = all(health_checks.values())
        
        return {
            'overall_healthy': overall_healthy,
            'checks': health_checks,
            'timestamp': time.time()
        }
    
    def _ping_host(self, host):
        """Basic connectivity check"""
        try:
            import subprocess
            result = subprocess.run(
                ['ping', '-c', '1', '-W', '3', host.hostname],
                capture_output=True,
                timeout=self.health_timeout
            )
            return result.returncode == 0
        except Exception:
            return False
    
    def _check_docker_service(self, host):
        """Check if Docker service is running"""
        try:
            docker_client = docker.DockerClient(base_url=f"tcp://{host.hostname}:2376")
            docker_client.ping()
            return True
        except Exception:
            return False
    
    def _check_resource_availability(self, host):
        """Check if host has adequate resources"""
        try:
            # Check CPU and memory usage
            cpu_usage = host.allocated_cpu / host.total_cpu
            memory_usage = host.allocated_memory / host.total_memory
            
            # Host is healthy if usage is below 90%
            return cpu_usage < 0.9 and memory_usage < 0.9
        except Exception:
            return False
    
    def _check_agent_health(self, host):
        """Check health of agents on host"""
        try:
            agents_on_host = self.get_agents_on_host(host.host_id)
            
            for agent in agents_on_host:
                if not self._ping_agent_health_endpoint(agent):
                    return False  # Any unhealthy agent fails the check
            
            return True
        except Exception:
            return False
    
    def _ping_agent_health_endpoint(self, agent):
        """Ping agent's health endpoint"""
        try:
            health_url = f"http://{agent.host_ip}:{agent.health_port}/health"
            response = requests.get(health_url, timeout=5)
            return response.status_code == 200
        except Exception:
            return False
    
    def _update_host_health_status(self, host_id, health_status):
        """Update host health status and handle transitions"""
        previous_status = self.host_health_status.get(host_id, {})
        self.host_health_status[host_id] = health_status
        
        # Check for health transitions
        was_healthy = previous_status.get('overall_healthy', True)
        is_healthy = health_status['overall_healthy']
        
        if was_healthy and not is_healthy:
            self._handle_host_became_unhealthy(host_id, health_status)
        elif not was_healthy and is_healthy:
            self._handle_host_became_healthy(host_id)
    
    def _handle_host_became_unhealthy(self, host_id, health_status):
        """Handle host becoming unhealthy"""
        log_warning(f"Host {host_id} became unhealthy: {health_status['checks']}")
        
        # Mark host as unavailable for new agents
        self.host_manager.mark_host_unavailable(host_id)
        
        # Optionally migrate agents to healthy hosts
        # (This could be implemented as a separate service)
        
    def _handle_host_became_healthy(self, host_id):
        """Handle host becoming healthy again"""
        log_info(f"Host {host_id} is healthy again")
        
        # Mark host as available for new agents
        self.host_manager.mark_host_available(host_id)
```

## Agent Host Discovery

### Dynamic Host Registration
```python
class HostDiscoveryService:
    """Discover and register agent hosts"""
    
    def __init__(self):
        self.discovery_methods = ['static_config', 'docker_swarm', 'manual_registration']
        self.registered_hosts = {}
        
    def discover_hosts(self):
        """Discover available agent hosts"""
        discovered_hosts = []
        
        for method in self.discovery_methods:
            try:
                hosts = self._discover_by_method(method)
                discovered_hosts.extend(hosts)
                log_info(f"Discovered {len(hosts)} hosts via {method}")
            except Exception as e:
                log_error(f"Host discovery failed for method {method}: {e}")
        
        # Register newly discovered hosts
        for host in discovered_hosts:
            self._register_host(host)
        
        return discovered_hosts
    
    def _discover_by_method(self, method):
        """Discover hosts using specific method"""
        if method == 'static_config':
            return self._discover_from_config()
        elif method == 'docker_swarm':
            return self._discover_from_docker_swarm()
        elif method == 'manual_registration':
            return self._discover_from_manual_registration()
        else:
            return []
    
    def _discover_from_config(self):
        """Discover hosts from static configuration"""
        config_hosts = [
            {
                'host_id': 'localhost',
                'hostname': 'localhost',
                'docker_port': 2376,
                'total_cpu': 4.0,
                'total_memory': 4096,
                'max_agent_capacity': 5
            }
        ]
        
        hosts = []
        for config in config_hosts:
            if self._validate_host_connectivity(config):
                hosts.append(HostInfo(
                    host_id=config['host_id'],
                    hostname=config['hostname'],
                    total_cpu=config['total_cpu'],
                    total_memory=config['total_memory'],
                    allocated_cpu=0.0,
                    allocated_memory=0,
                    current_agent_count=0,
                    max_agent_capacity=config['max_agent_capacity'],
                    is_healthy=True,
                    last_updated=time.time()
                ))
        
        return hosts
    
    def _validate_host_connectivity(self, host_config):
        """Validate that host is reachable and has Docker"""
        try:
            # Test Docker connectivity
            docker_client = docker.DockerClient(
                base_url=f"tcp://{host_config['hostname']}:{host_config['docker_port']}"
            )
            docker_client.ping()
            return True
        except Exception as e:
            log_warning(f"Host {host_config['host_id']} validation failed: {e}")
            return False
    
    def _register_host(self, host_info):
        """Register discovered host"""
        self.registered_hosts[host_info.host_id] = host_info
        
        # Update database
        self.db.execute("""
            INSERT INTO agent_hosts 
            (host_id, hostname, total_cpu, total_memory, max_agent_capacity, 
             is_healthy, last_health_check)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (host_id) DO UPDATE SET
                total_cpu = EXCLUDED.total_cpu,
                total_memory = EXCLUDED.total_memory,
                max_agent_capacity = EXCLUDED.max_agent_capacity,
                last_health_check = EXCLUDED.last_health_check
        """, (
            host_info.host_id,
            host_info.hostname,
            host_info.total_cpu,
            host_info.total_memory,
            host_info.max_agent_capacity,
            host_info.is_healthy,
            datetime.utcnow()
        ))
        
        log_info(f"Registered host: {host_info.host_id}")

class AgentDistributor:
    """Distribute agents across available hosts"""
    
    def __init__(self, host_selector, host_tracker):
        self.host_selector = host_selector
        self.host_tracker = host_tracker
        
    def assign_agent_to_host(self, agent_id, agent_requirements=None):
        """Assign agent to optimal host"""
        
        # Get available hosts
        available_hosts = self.host_tracker.get_available_hosts()
        
        if not available_hosts:
            return None, "No available hosts"
        
        # Select best host
        selected_host, reason = self.host_selector.select_host_for_agent(
            available_hosts, agent_requirements
        )
        
        if not selected_host:
            return None, reason
        
        # Allocate resources
        agent_cpu = agent_requirements.get('cpu', 0.5) if agent_requirements else 0.5
        agent_memory = agent_requirements.get('memory', 512) if agent_requirements else 512
        
        success, allocation_reason = self.host_tracker.allocate_agent_to_host(
            selected_host.host_id, agent_cpu, agent_memory
        )
        
        if not success:
            return None, f"Resource allocation failed: {allocation_reason}"
        
        # Record assignment
        self._record_agent_assignment(agent_id, selected_host.host_id)
        
        log_info(f"Assigned agent {agent_id} to host {selected_host.host_id}")
        return selected_host, "Assignment successful"
    
    def _record_agent_assignment(self, agent_id, host_id):
        """Record agent-to-host assignment"""
        self.db.execute("""
            UPDATE agents 
            SET host_id = %s, assigned_at = %s
            WHERE agent_id = %s
        """, (host_id, datetime.utcnow(), agent_id))
```

This implements the simple "least loaded" distribution strategy with comprehensive host health monitoring and dynamic discovery capabilities.
