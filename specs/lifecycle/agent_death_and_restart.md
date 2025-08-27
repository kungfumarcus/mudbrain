# Agent Death and Lifecycle Management

## Death Detection and Handling

### Automatic Death Detection
```python
class AgentDeathMonitor:
    """Monitor agent death through MUD output patterns"""
    
    def __init__(self, mud_interface):
        self.mud_interface = mud_interface
        self.death_patterns = [
            r"(\w+) has died",
            r"(\w+) is killed",
            r"(\w+) falls to the ground",
            r"(\w+) breathes no more",
            r"You have been slain",
            r"GAME OVER",
            r"(\w+) dies\.",
            r"The ghost of (\w+)"
        ]
        self.agent_status = {}  # agent_id -> status
        
    def monitor_agent_status(self):
        """Continuously monitor MUD output for death events"""
        while True:
            try:
                mud_output = self.mud_interface.read_output()
                if mud_output:
                    self._check_for_death_events(mud_output)
                
                time.sleep(0.1)  # 100ms polling interval
                
            except Exception as e:
                log_error(f"Death monitoring error: {e}")
                time.sleep(1)  # Back off on error
    
    def _check_for_death_events(self, mud_output):
        """Check MUD output for agent death patterns"""
        for pattern in self.death_patterns:
            match = re.search(pattern, mud_output, re.IGNORECASE)
            if match:
                # Extract agent name from death message
                agent_name = match.group(1) if match.groups() else None
                if agent_name:
                    agent_id = self._resolve_agent_id(agent_name)
                    if agent_id:
                        self._handle_agent_death(agent_id, mud_output)
    
    def _handle_agent_death(self, agent_id, death_message):
        """Handle agent death event"""
        log_info(f"Agent death detected: {agent_id}")
        
        # Update agent status
        self.agent_status[agent_id] = {
            'status': 'dead',
            'death_time': time.time(),
            'death_message': death_message,
            'death_cause': self._classify_death_cause(death_message)
        }
        
        # Notify lifecycle manager
        self.lifecycle_manager.handle_death(agent_id, death_message)
        
        # Update database
        self._record_death_event(agent_id, death_message)
    
    def _classify_death_cause(self, death_message):
        """Classify cause of death from message"""
        cause_patterns = {
            'combat': [r'killed by', r'slain by', r'defeated by'],
            'starvation': [r'starves', r'hunger', r'famished'],
            'drowning': [r'drowns', r'underwater'],
            'falling': [r'falls', r'plummets'],
            'poison': [r'poison', r'toxic'],
            'unknown': [r'.*']  # Catch-all
        }
        
        for cause, patterns in cause_patterns.items():
            for pattern in patterns:
                if re.search(pattern, death_message, re.IGNORECASE):
                    return cause
        
        return 'unknown'
```

### Death Event Recording
```python
class DeathEventRecorder:
    """Record death events for analysis"""
    
    def __init__(self, database):
        self.db = database
        
    def record_death(self, agent_id, death_message, death_cause):
        """Record death event in database"""
        death_event = {
            'agent_id': agent_id,
            'death_time': datetime.utcnow(),
            'death_message': death_message,
            'death_cause': death_cause,
            'session_duration': self._calculate_session_duration(agent_id),
            'final_location': self._get_agent_location(agent_id),
            'experience_buffer_size': self._get_experience_buffer_size(agent_id)
        }
        
        self.db.execute("""
            INSERT INTO agent_deaths 
            (agent_id, death_time, death_message, death_cause, 
             session_duration, final_location, experience_buffer_size)
            VALUES (%(agent_id)s, %(death_time)s, %(death_message)s, 
                   %(death_cause)s, %(session_duration)s, %(final_location)s,
                   %(experience_buffer_size)s)
        """, death_event)
        
        log_info(f"Death recorded for agent {agent_id}: {death_cause} after {death_event['session_duration']}s")
    
    def get_death_statistics(self, time_window_hours=24):
        """Get death statistics for analysis"""
        cutoff_time = datetime.utcnow() - timedelta(hours=time_window_hours)
        
        stats = self.db.execute("""
            SELECT 
                death_cause,
                COUNT(*) as death_count,
                AVG(session_duration) as avg_survival_time,
                MIN(session_duration) as min_survival_time,
                MAX(session_duration) as max_survival_time
            FROM agent_deaths 
            WHERE death_time > %s
            GROUP BY death_cause
            ORDER BY death_count DESC
        """, (cutoff_time,)).fetchall()
        
        return stats
```

## Automatic Restart Process

### Restart Decision Logic
```python
class AgentRestartManager:
    """Manage automatic agent restart after death"""
    
    def __init__(self):
        self.restart_policies = {
            'combat': {'enabled': True, 'delay': 60},      # 1 minute
            'starvation': {'enabled': True, 'delay': 30},   # 30 seconds
            'drowning': {'enabled': True, 'delay': 45},     # 45 seconds
            'falling': {'enabled': True, 'delay': 60},      # 1 minute
            'poison': {'enabled': True, 'delay': 45},       # 45 seconds
            'unknown': {'enabled': True, 'delay': 120}      # 2 minutes (more cautious)
        }
        self.restart_limits = {
            'max_restarts_per_hour': 5,
            'max_consecutive_quick_deaths': 3,  # Deaths under 2 minutes
            'quick_death_threshold': 120  # seconds
        }
        self.restart_history = {}  # agent_id -> restart history
        
    def should_restart_agent(self, agent_id, death_cause):
        """Determine if agent should be automatically restarted"""
        
        # Check restart policy for death cause
        policy = self.restart_policies.get(death_cause, self.restart_policies['unknown'])
        if not policy['enabled']:
            log_info(f"Restart disabled for death cause: {death_cause}")
            return False, "Restart policy disabled"
        
        # Check restart rate limits
        if not self._check_restart_limits(agent_id):
            log_info(f"Restart rate limit exceeded for agent {agent_id}")
            return False, "Rate limit exceeded"
        
        # Check for problematic death patterns
        if self._detect_death_loop(agent_id):
            log_warning(f"Death loop detected for agent {agent_id}")
            return False, "Death loop detected"
        
        return True, f"Restart approved with {policy['delay']}s delay"
    
    def _check_restart_limits(self, agent_id):
        """Check if agent has exceeded restart limits"""
        now = time.time()
        history = self.restart_history.get(agent_id, [])
        
        # Remove old restart records (older than 1 hour)
        recent_restarts = [r for r in history if now - r['timestamp'] < 3600]
        self.restart_history[agent_id] = recent_restarts
        
        # Check hourly limit
        if len(recent_restarts) >= self.restart_limits['max_restarts_per_hour']:
            return False
        
        # Check for consecutive quick deaths
        quick_deaths = 0
        for i, restart in enumerate(recent_restarts[-3:]):  # Last 3 restarts
            if restart.get('survival_time', 0) < self.restart_limits['quick_death_threshold']:
                quick_deaths += 1
            else:
                break  # Non-quick death breaks the sequence
        
        if quick_deaths >= self.restart_limits['max_consecutive_quick_deaths']:
            return False
        
        return True
    
    def _detect_death_loop(self, agent_id):
        """Detect if agent is stuck in a death loop"""
        history = self.restart_history.get(agent_id, [])
        if len(history) < 3:
            return False
        
        # Check last 3 deaths for same location and cause
        recent_deaths = history[-3:]
        locations = [d.get('final_location') for d in recent_deaths]
        causes = [d.get('death_cause') for d in recent_deaths]
        
        # Death loop: same location + same cause + all quick deaths
        same_location = len(set(locations)) == 1
        same_cause = len(set(causes)) == 1
        all_quick = all(d.get('survival_time', 0) < 60 for d in recent_deaths)
        
        return same_location and same_cause and all_quick
    
    def schedule_restart(self, agent_id, death_cause):
        """Schedule agent restart with appropriate delay"""
        should_restart, reason = self.should_restart_agent(agent_id, death_cause)
        
        if not should_restart:
            log_info(f"Agent {agent_id} restart denied: {reason}")
            return False
        
        # Get restart delay
        delay = self.restart_policies[death_cause]['delay']
        
        # Schedule restart
        restart_time = time.time() + delay
        restart_task = {
            'agent_id': agent_id,
            'restart_time': restart_time,
            'death_cause': death_cause,
            'scheduled_at': time.time()
        }
        
        # Add to restart queue
        self.restart_queue.put(restart_task)
        
        log_info(f"Agent {agent_id} restart scheduled in {delay}s (cause: {death_cause})")
        return True
```

### Restart Execution
```python
class AgentRestartExecutor:
    """Execute scheduled agent restarts"""
    
    def __init__(self, agent_factory, restart_queue):
        self.agent_factory = agent_factory
        self.restart_queue = restart_queue
        self.running = True
        
    def run_restart_processor(self):
        """Process restart queue"""
        while self.running:
            try:
                # Check for scheduled restarts
                restart_task = self.restart_queue.get(timeout=1)
                
                # Wait for restart time
                wait_time = restart_task['restart_time'] - time.time()
                if wait_time > 0:
                    log_info(f"Waiting {wait_time:.1f}s to restart {restart_task['agent_id']}")
                    time.sleep(wait_time)
                
                # Execute restart
                self._execute_restart(restart_task)
                
            except queue.Empty:
                continue  # No restarts pending
            except Exception as e:
                log_error(f"Restart processing error: {e}")
                time.sleep(5)  # Back off on error
    
    def _execute_restart(self, restart_task):
        """Execute agent restart"""
        agent_id = restart_task['agent_id']
        
        try:
            log_info(f"Restarting agent {agent_id}")
            
            # Clean up old agent resources
            self._cleanup_dead_agent(agent_id)
            
            # Create new agent instance
            new_agent = self.agent_factory.create_agent(
                agent_id=agent_id,
                agent_type='graph_ppo',
                restart_from_death=True
            )
            
            # Record restart event
            self._record_restart_event(agent_id, restart_task)
            
            log_info(f"Agent {agent_id} successfully restarted")
            
        except Exception as e:
            log_error(f"Failed to restart agent {agent_id}: {e}")
            
            # Retry restart after delay if it's a transient error
            if self._is_transient_error(e):
                retry_task = restart_task.copy()
                retry_task['restart_time'] = time.time() + 300  # 5 minute delay
                retry_task['retry_count'] = retry_task.get('retry_count', 0) + 1
                
                if retry_task['retry_count'] < 3:  # Max 3 retries
                    self.restart_queue.put(retry_task)
                    log_info(f"Scheduled restart retry for agent {agent_id}")
    
    def _cleanup_dead_agent(self, agent_id):
        """Clean up resources from dead agent"""
        # Stop agent container
        self.container_manager.stop_agent_container(agent_id)
        
        # Close Neo4j connections
        self.graph_manager.cleanup_agent_graph(agent_id)
        
        # Clear agent state from memory
        self.agent_registry.remove_agent(agent_id)
        
        log_info(f"Cleaned up resources for dead agent {agent_id}")
    
    def _is_transient_error(self, error):
        """Check if error is likely transient and worth retrying"""
        transient_indicators = [
            "connection", "timeout", "resource", "temporary", "busy"
        ]
        error_str = str(error).lower()
        return any(indicator in error_str for indicator in transient_indicators)
```

## Population Management

### Population Target Maintenance
```python
class PopulationManager:
    """Maintain target agent population"""
    
    def __init__(self, target_population=15):
        self.target_population = target_population
        self.population_buffer = 3  # Keep 3 extra agents queued
        self.active_agents = set()
        self.queued_agents = set()
        
    def maintain_population(self):
        """Ensure target population is maintained"""
        while True:
            try:
                current_active = len(self.active_agents)
                current_queued = len(self.queued_agents)
                total_agents = current_active + current_queued
                
                needed_agents = (self.target_population + self.population_buffer) - total_agents
                
                if needed_agents > 0:
                    log_info(f"Population below target: {total_agents}/{self.target_population + self.population_buffer}")
                    log_info(f"Creating {needed_agents} new agents")
                    
                    for i in range(needed_agents):
                        self._create_queued_agent()
                
                # Sleep before next check
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                log_error(f"Population management error: {e}")
                time.sleep(60)  # Back off on error
    
    def _create_queued_agent(self):
        """Create a new agent in queued state"""
        agent_id = f"agent_{int(time.time())}_{random.randint(1000, 9999)}"
        
        # Add to agent management database
        self.db.execute("""
            INSERT INTO agents (agent_id, status, created_at, agent_type)
            VALUES (%s, 'queued', %s, 'graph_ppo')
        """, (agent_id, datetime.utcnow()))
        
        self.queued_agents.add(agent_id)
        log_info(f"Created queued agent: {agent_id}")
    
    def handle_agent_death(self, agent_id):
        """Handle agent death for population management"""
        if agent_id in self.active_agents:
            self.active_agents.remove(agent_id)
            log_info(f"Removed dead agent from active population: {agent_id}")
        
        # Population maintenance will automatically create replacement
    
    def handle_agent_activation(self, agent_id):
        """Handle agent moving from queued to active"""
        if agent_id in self.queued_agents:
            self.queued_agents.remove(agent_id)
        self.active_agents.add(agent_id)
        log_info(f"Agent activated: {agent_id}")
```

This captures your key insights: death detection through MUD output patterns, automatic restart with rate limiting and death loop detection, and population management to maintain target numbers.
