# Scaling and Performance Strategy

## MVP Success Criteria: 2-3 Agents

### Success Definition
**MVP succeeds if 2-3 agents can run simultaneously and demonstrate basic learning behavior.** This focused scope allows thorough validation of core architecture before scaling.

### Performance Targets for MVP
```python
# config/mvp_performance_targets.yaml
mvp_success_criteria:
  minimum_agents: 2
  target_agents: 3
  success_duration: "24_hours"  # Agents must run successfully for 24 hours
  
  per_agent_targets:
    survival_time:
      minimum: 300      # 5 minutes minimum survival
      target: 1800      # 30 minutes target survival
      
    learning_indicators:
      action_diversity_improvement: 0.2    # 20% increase in action diversity
      survival_time_improvement: 0.3       # 30% increase in average survival
      performance_stability: 0.1           # <10% variance in performance over 4 hour window
      
    resource_consumption:
      cpu_per_agent: "500m"               # 0.5 CPU cores
      memory_per_agent: "512Mi"           # 512 MB RAM
      neo4j_storage_per_agent: "100Mi"    # 100 MB Neo4j data
      
    responsiveness:
      action_latency: 2.0                 # <2 seconds per action
      mud_response_time: 1.0              # <1 second MUD response processing
      training_completion: 30.0           # <30 seconds per training session

  system_targets:
    uptime: 0.95                          # 95% uptime over 24 hours
    max_restart_rate: 3                   # Max 3 restarts per agent per hour
    death_loop_prevention: true           # No agent stuck in death loops
```

### MVP Validation Framework
```python
class MVPValidator:
    """Validate MVP success criteria"""
    
    def __init__(self):
        self.validation_window = 24 * 3600  # 24 hours in seconds
        self.success_criteria = self._load_success_criteria()
        self.validation_start_time = None
        
    def start_mvp_validation(self):
        """Begin MVP validation period"""
        self.validation_start_time = time.time()
        log_info("Starting MVP validation period (24 hours)")
        
        # Schedule validation checks
        self._schedule_validation_checks()
    
    def _schedule_validation_checks(self):
        """Schedule periodic validation checks"""
        threading.Timer(3600, self._hourly_validation_check).start()  # Every hour
        threading.Timer(self.validation_window, self._final_validation).start()  # Final check
    
    def _hourly_validation_check(self):
        """Perform hourly validation check"""
        if not self.validation_start_time:
            return
        
        elapsed_time = time.time() - self.validation_start_time
        progress = elapsed_time / self.validation_window
        
        validation_results = self._check_current_status()
        
        log_info(f"MVP Validation Progress: {progress:.1%}")
        log_info(f"Current Status: {validation_results['summary']}")
        
        # Continue hourly checks if validation period isn't over
        if elapsed_time < self.validation_window:
            threading.Timer(3600, self._hourly_validation_check).start()
    
    def _check_current_status(self):
        """Check current system status against MVP criteria"""
        
        # Agent count check
        active_agents = self._get_active_agent_count()
        agent_count_ok = active_agents >= self.success_criteria['minimum_agents']
        
        # Performance checks per agent
        agent_performance = {}
        for agent_id in self._get_active_agents():
            performance = self._check_agent_performance(agent_id)
            agent_performance[agent_id] = performance
        
        # System health checks
        system_health = self._check_system_health()
        
        # Overall success assessment
        success_indicators = {
            'sufficient_agents': agent_count_ok,
            'agents_learning': self._check_learning_indicators(agent_performance),
            'system_stable': system_health['stable'],
            'no_death_loops': system_health['no_death_loops']
        }
        
        overall_success = all(success_indicators.values())
        
        return {
            'overall_success': overall_success,
            'success_indicators': success_indicators,
            'active_agents': active_agents,
            'agent_performance': agent_performance,
            'system_health': system_health,
            'summary': 'PASS' if overall_success else 'FAIL'
        }
    
    def _check_agent_performance(self, agent_id):
        """Check individual agent performance"""
        
        # Get recent performance data
        performance_data = self._get_agent_performance_data(agent_id, hours=4)
        
        if not performance_data:
            return {'status': 'no_data', 'meets_criteria': False}
        
        # Calculate performance metrics
        avg_survival = sum(p['survival_time'] for p in performance_data) / len(performance_data)
        action_diversity = self._calculate_action_diversity(performance_data)
        response_times = [p['response_time'] for p in performance_data if 'response_time' in p]
        avg_response_time = sum(response_times) / len(response_times) if response_times else float('inf')
        
        # Check against criteria
        criteria = self.success_criteria['per_agent_targets']
        meets_criteria = (
            avg_survival >= criteria['survival_time']['minimum'] and
            action_diversity >= 1.0 and  # Basic threshold for diversity
            avg_response_time <= criteria['responsiveness']['action_latency']
        )
        
        return {
            'status': 'meeting_criteria' if meets_criteria else 'below_criteria',
            'meets_criteria': meets_criteria,
            'avg_survival_time': avg_survival,
            'action_diversity': action_diversity,
            'avg_response_time': avg_response_time,
            'data_points': len(performance_data)
        }
    
    def _final_validation(self):
        """Perform final MVP validation"""
        if not self.validation_start_time:
            return
        
        log_info("Performing final MVP validation")
        
        final_results = self._check_current_status()
        
        # Comprehensive validation report
        validation_report = {
            'validation_period': f"{self.validation_window / 3600} hours",
            'start_time': self.validation_start_time,
            'end_time': time.time(),
            'mvp_success': final_results['overall_success'],
            'detailed_results': final_results,
            'recommendations': self._generate_recommendations(final_results)
        }
        
        # Save validation report
        self._save_validation_report(validation_report)
        
        if validation_report['mvp_success']:
            log_info("🎉 MVP VALIDATION SUCCESSFUL! Ready for scaling phase.")
        else:
            log_warning("❌ MVP validation failed. Review issues before scaling.")
        
        return validation_report
```

## Scaling Strategy: Post-MVP

### Gradual Scaling Approach
```python
class ScalingManager:
    """Manage gradual scaling after MVP success"""
    
    def __init__(self):
        self.scaling_phases = [
            {'name': 'MVP', 'agent_count': 3, 'duration_hours': 24},
            {'name': 'Phase1', 'agent_count': 6, 'duration_hours': 48},
            {'name': 'Phase2', 'agent_count': 12, 'duration_hours': 72},
            {'name': 'Phase3', 'agent_count': 20, 'duration_hours': 168}  # 1 week
        ]
        self.current_phase = 0
        self.scaling_metrics = {}
        
    def initiate_scaling_phase(self, phase_index):
        """Initiate specific scaling phase"""
        if phase_index >= len(self.scaling_phases):
            log_error("Invalid scaling phase")
            return False
        
        phase = self.scaling_phases[phase_index]
        self.current_phase = phase_index
        
        log_info(f"Starting scaling phase: {phase['name']} ({phase['agent_count']} agents)")
        
        # Gradually add agents
        return self._scale_to_target(phase['agent_count'])
    
    def _scale_to_target(self, target_agent_count):
        """Gradually scale to target agent count"""
        current_count = self._get_active_agent_count()
        
        if current_count >= target_agent_count:
            log_info(f"Already at or above target: {current_count}/{target_agent_count}")
            return True
        
        agents_to_add = target_agent_count - current_count
        
        # Add agents gradually (1 every 5 minutes to monitor impact)
        for i in range(agents_to_add):
            try:
                # Check system health before adding agent
                if not self._system_health_check():
                    log_warning("System health check failed - pausing scaling")
                    return False
                
                # Add one agent
                new_agent_id = self._create_new_agent()
                log_info(f"Added agent {new_agent_id} ({current_count + i + 1}/{target_agent_count})")
                
                # Wait before adding next agent
                if i < agents_to_add - 1:  # Don't wait after the last agent
                    time.sleep(300)  # 5 minutes between agents
                
            except Exception as e:
                log_error(f"Failed to add agent during scaling: {e}")
                return False
        
        log_info(f"Scaling complete: {target_agent_count} agents")
        return True
    
    def monitor_scaling_health(self):
        """Monitor system health during scaling"""
        while True:
            try:
                health_metrics = {
                    'timestamp': time.time(),
                    'active_agents': self._get_active_agent_count(),
                    'cpu_usage': self._get_system_cpu_usage(),
                    'memory_usage': self._get_system_memory_usage(),
                    'average_response_time': self._get_average_response_time(),
                    'death_rate': self._get_death_rate(),
                    'training_frequency': self._get_training_frequency()
                }
                
                # Store metrics
                self.scaling_metrics[time.time()] = health_metrics
                
                # Check for scaling issues
                self._check_scaling_health(health_metrics)
                
                time.sleep(60)  # Check every minute during scaling
                
            except Exception as e:
                log_error(f"Scaling health monitoring error: {e}")
                time.sleep(300)  # Back off on error
    
    def _check_scaling_health(self, metrics):
        """Check if scaling is causing issues"""
        warning_thresholds = {
            'cpu_usage': 0.8,          # 80% CPU
            'memory_usage': 0.8,       # 80% memory
            'average_response_time': 5.0,  # 5 seconds
            'death_rate': 0.5          # 50% death rate
        }
        
        issues = []
        for metric, threshold in warning_thresholds.items():
            if metrics[metric] > threshold:
                issues.append(f"{metric} above threshold: {metrics[metric]:.2f}")
        
        if issues:
            log_warning(f"Scaling health issues detected: {', '.join(issues)}")
            
            # Consider pausing scaling or reducing agent count
            if len(issues) >= 2:  # Multiple issues
                log_warning("Multiple issues - considering scaling pause")
                self._handle_scaling_issues(metrics, issues)
    
    def _handle_scaling_issues(self, metrics, issues):
        """Handle issues during scaling"""
        
        # Severe issues - reduce agent count
        if metrics['cpu_usage'] > 0.9 or metrics['memory_usage'] > 0.9:
            log_warning("Severe resource issues - reducing agent count")
            self._reduce_agent_count(reduction_ratio=0.2)  # Remove 20% of agents
        
        # Moderate issues - pause scaling
        elif len(issues) >= 2:
            log_info("Moderate issues - pausing scaling for 30 minutes")
            time.sleep(1800)  # 30 minute pause
```

## Performance Monitoring

### Real-time Performance Tracking
```python
class PerformanceMonitor:
    """Monitor system performance in real-time"""
    
    def __init__(self):
        self.performance_history = []
        self.alert_thresholds = {
            'cpu_usage': {'warning': 0.7, 'critical': 0.9},
            'memory_usage': {'warning': 0.7, 'critical': 0.9},
            'response_time': {'warning': 3.0, 'critical': 10.0},
            'agent_death_rate': {'warning': 0.3, 'critical': 0.6}
        }
        
    def collect_performance_metrics(self):
        """Collect comprehensive performance metrics"""
        metrics = {
            'timestamp': time.time(),
            'system': self._collect_system_metrics(),
            'agents': self._collect_agent_metrics(),
            'mud': self._collect_mud_metrics(),
            'database': self._collect_database_metrics()
        }
        
        self.performance_history.append(metrics)
        
        # Keep only recent history (last 24 hours)
        cutoff_time = time.time() - (24 * 3600)
        self.performance_history = [
            m for m in self.performance_history 
            if m['timestamp'] > cutoff_time
        ]
        
        # Check for performance alerts
        self._check_performance_alerts(metrics)
        
        return metrics
    
    def _collect_system_metrics(self):
        """Collect system-level metrics"""
        import psutil
        
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'network_io': psutil.net_io_counters()._asdict(),
            'load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
        }
    
    def _collect_agent_metrics(self):
        """Collect agent-specific metrics"""
        agents = self._get_all_active_agents()
        
        agent_metrics = {
            'total_count': len(agents),
            'average_survival_time': 0,
            'average_response_time': 0,
            'training_frequency': 0,
            'death_rate_last_hour': 0
        }
        
        if agents:
            # Calculate averages
            survival_times = [self._get_agent_survival_time(a) for a in agents]
            agent_metrics['average_survival_time'] = sum(survival_times) / len(survival_times)
            
            response_times = [self._get_agent_response_time(a) for a in agents]
            valid_response_times = [rt for rt in response_times if rt is not None]
            if valid_response_times:
                agent_metrics['average_response_time'] = sum(valid_response_times) / len(valid_response_times)
        
        return agent_metrics
    
    def _check_performance_alerts(self, metrics):
        """Check metrics against alert thresholds"""
        
        # System CPU alert
        cpu_usage = metrics['system']['cpu_percent'] / 100.0
        if cpu_usage >= self.alert_thresholds['cpu_usage']['critical']:
            self._send_alert('CRITICAL', f"CPU usage critical: {cpu_usage:.1%}")
        elif cpu_usage >= self.alert_thresholds['cpu_usage']['warning']:
            self._send_alert('WARNING', f"CPU usage high: {cpu_usage:.1%}")
        
        # Memory alert
        memory_usage = metrics['system']['memory_percent'] / 100.0
        if memory_usage >= self.alert_thresholds['memory_usage']['critical']:
            self._send_alert('CRITICAL', f"Memory usage critical: {memory_usage:.1%}")
        elif memory_usage >= self.alert_thresholds['memory_usage']['warning']:
            self._send_alert('WARNING', f"Memory usage high: {memory_usage:.1%}")
        
        # Response time alert
        avg_response = metrics['agents']['average_response_time']
        if avg_response >= self.alert_thresholds['response_time']['critical']:
            self._send_alert('CRITICAL', f"Response time critical: {avg_response:.1f}s")
        elif avg_response >= self.alert_thresholds['response_time']['warning']:
            self._send_alert('WARNING', f"Response time high: {avg_response:.1f}s")
    
    def _send_alert(self, level, message):
        """Send performance alert"""
        timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        alert_message = f"[{level}] {timestamp}: {message}"
        
        log_warning(alert_message)
        
        # Could also send to external alerting system
        # self.alerting_service.send_alert(level, message)
```

This captures your approach: start small with 2-3 agents for MVP validation, then scale gradually with careful monitoring at each phase.
