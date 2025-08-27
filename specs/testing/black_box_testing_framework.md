# Testing Framework

## Black Box Testing Philosophy

### Zero Internal Coupling
All testing operates through **public interfaces only** - no access to internal agent state, training metrics, or neural network weights.

### Observable Behavior Focus
```python
class AgentTester:
    """Black box tester with zero access to agent internals"""
    
    def __init__(self, mud_interface):
        self.mud_interface = mud_interface
        self.test_scenarios = []
        self.forbidden_imports = [
            "torch", "graph_ppo", "neo4j", "agent_internals"
        ]
    
    def test_agent_behavior(self, agent_id, scenario):
        """Test agent through MUD commands only"""
        
        # Setup test scenario in MUD
        self._setup_scenario(scenario)
        
        # Observe agent behavior through MUD output
        observations = []
        start_time = time.time()
        
        while time.time() - start_time < scenario.timeout:
            # Read MUD output
            mud_output = self.mud_interface.read_output()
            if mud_output:
                observations.append({
                    'timestamp': time.time(),
                    'output': mud_output,
                    'agent_id': self._extract_agent_id(mud_output)
                })
            
            time.sleep(0.1)  # 100ms polling
        
        # Analyze behavior patterns
        return self._analyze_behavior(observations, scenario)
    
    def _analyze_behavior(self, observations, scenario):
        """Analyze observable agent behavior"""
        agent_actions = [obs for obs in observations 
                        if obs['agent_id'] == scenario.target_agent]
        
        behavior_metrics = {
            'action_frequency': len(agent_actions) / scenario.timeout,
            'survival_time': self._calculate_survival_time(agent_actions),
            'action_diversity': self._calculate_action_diversity(agent_actions),
            'response_time': self._calculate_response_times(agent_actions),
            'goal_achievement': self._check_goal_achievement(agent_actions, scenario.goals)
        }
        
        return behavior_metrics
```

## Test Scenario Framework

### Scenario Definition
```python
@dataclass
class TestScenario:
    """Define a testable scenario"""
    name: str
    description: str
    timeout: int  # seconds
    target_agent: str
    goals: List[str]  # Observable goals like "reach room X", "survive Y seconds"
    environment_setup: Dict[str, Any]
    success_criteria: Dict[str, Any]

# Example scenarios
BASIC_MOVEMENT = TestScenario(
    name="basic_movement",
    description="Agent should explore basic room navigation",
    timeout=60,
    target_agent="test_agent_1",
    goals=["visit_3_rooms", "survive_60_seconds"],
    environment_setup={
        "spawn_room": "limbo",
        "available_exits": ["north", "south", "east", "west"],
        "hostile_mobs": False
    },
    success_criteria={
        "rooms_visited": 3,
        "survival_time": 60,
        "action_frequency": 0.5  # At least one action every 2 seconds
    }
)

COMBAT_SURVIVAL = TestScenario(
    name="combat_survival",
    description="Agent should survive basic combat encounter",
    timeout=120,
    target_agent="test_agent_2",
    goals=["survive_combat", "defeat_enemy"],
    environment_setup={
        "spawn_room": "combat_arena",
        "enemy_type": "goblin",
        "enemy_level": 1,
        "agent_equipment": ["sword", "shield"]
    },
    success_criteria={
        "survival_time": 60,
        "enemy_defeated": True,
        "used_equipment": True
    }
)
```

### Observable Metrics
```python
class BehaviorAnalyzer:
    """Analyze agent behavior from MUD output only"""
    
    def calculate_action_diversity(self, agent_actions):
        """Measure variety in agent's action choices"""
        action_types = set()
        for action in agent_actions:
            # Extract action type from MUD output
            action_type = self._extract_action_type(action['output'])
            if action_type:
                action_types.add(action_type)
        
        # Shannon entropy of action distribution
        if not action_types:
            return 0.0
        
        action_counts = {}
        for action in agent_actions:
            action_type = self._extract_action_type(action['output'])
            action_counts[action_type] = action_counts.get(action_type, 0) + 1
        
        total_actions = sum(action_counts.values())
        entropy = 0.0
        for count in action_counts.values():
            p = count / total_actions
            entropy -= p * math.log2(p) if p > 0 else 0
        
        return entropy
    
    def calculate_learning_indicators(self, behavior_sessions):
        """Detect learning through behavior change over time"""
        if len(behavior_sessions) < 2:
            return {"learning_detected": False}
        
        # Compare early vs late behavior
        early_sessions = behavior_sessions[:len(behavior_sessions)//3]
        late_sessions = behavior_sessions[-len(behavior_sessions)//3:]
        
        early_survival = sum(s['survival_time'] for s in early_sessions) / len(early_sessions)
        late_survival = sum(s['survival_time'] for s in late_sessions) / len(late_sessions)
        
        early_diversity = sum(s['action_diversity'] for s in early_sessions) / len(early_sessions)
        late_diversity = sum(s['action_diversity'] for s in late_sessions) / len(late_sessions)
        
        return {
            "learning_detected": late_survival > early_survival * 1.2,  # 20% improvement
            "survival_improvement": (late_survival - early_survival) / early_survival,
            "diversity_change": late_diversity - early_diversity,
            "early_avg_survival": early_survival,
            "late_avg_survival": late_survival
        }
    
    def _extract_action_type(self, mud_output):
        """Extract action type from MUD output"""
        # Pattern matching for common MUD actions
        action_patterns = {
            r'(\w+) moves? (north|south|east|west)': 'movement',
            r'(\w+) attacks? (\w+)': 'combat',
            r'(\w+) says?: ': 'communication',
            r'(\w+) gets? (\w+)': 'item_interaction',
            r'(\w+) uses? (\w+)': 'item_use',
            r'(\w+) looks? ': 'observation'
        }
        
        for pattern, action_type in action_patterns.items():
            if re.search(pattern, mud_output, re.IGNORECASE):
                return action_type
        
        return 'unknown'
```

## Automated Test Execution

### Test Runner
```python
class AutomatedTestRunner:
    """Run tests without human intervention"""
    
    def __init__(self):
        self.test_scenarios = [BASIC_MOVEMENT, COMBAT_SURVIVAL]
        self.test_agents = []
        self.results_db = TestResultsDatabase()
        
    def run_daily_tests(self):
        """Automated daily test execution"""
        log_info("Starting automated test run")
        
        # Create fresh test agents
        test_agents = self._spawn_test_agents(count=3)
        
        test_results = []
        for scenario in self.test_scenarios:
            for agent in test_agents:
                result = self._run_scenario_test(agent, scenario)
                test_results.append(result)
                
                # Brief cooldown between tests
                time.sleep(30)
        
        # Cleanup test agents
        self._cleanup_test_agents(test_agents)
        
        # Store results and generate report
        self.results_db.store_results(test_results)
        self._generate_test_report(test_results)
        
        return test_results
    
    def _spawn_test_agents(self, count):
        """Create temporary agents for testing"""
        test_agents = []
        for i in range(count):
            agent_config = {
                'agent_type': 'graph_ppo',
                'testing_mode': True,
                'resource_limits': {
                    'cpu': '250m',  # Lower resources for test agents
                    'memory': '256Mi'
                }
            }
            
            agent_id = f"test_agent_{i}_{int(time.time())}"
            agent = self.agent_factory.create_agent(agent_id, agent_config)
            test_agents.append(agent)
        
        return test_agents
    
    def _run_scenario_test(self, agent, scenario):
        """Execute a single scenario test"""
        start_time = time.time()
        
        try:
            # Setup test environment
            self._setup_test_environment(scenario)
            
            # Run test
            behavior_metrics = self.tester.test_agent_behavior(agent.id, scenario)
            
            # Evaluate success
            success = self._evaluate_success(behavior_metrics, scenario.success_criteria)
            
            return {
                'timestamp': start_time,
                'agent_id': agent.id,
                'scenario': scenario.name,
                'success': success,
                'metrics': behavior_metrics,
                'duration': time.time() - start_time
            }
            
        except Exception as e:
            log_error(f"Test failed for agent {agent.id}, scenario {scenario.name}: {e}")
            return {
                'timestamp': start_time,
                'agent_id': agent.id,
                'scenario': scenario.name,
                'success': False,
                'error': str(e),
                'duration': time.time() - start_time
            }
    
    def _generate_test_report(self, test_results):
        """Generate automated test report"""
        total_tests = len(test_results)
        successful_tests = len([r for r in test_results if r.get('success', False)])
        success_rate = successful_tests / total_tests if total_tests > 0 else 0
        
        report = {
            'timestamp': time.time(),
            'total_tests': total_tests,
            'successful_tests': successful_tests,
            'success_rate': success_rate,
            'scenarios_tested': list(set(r['scenario'] for r in test_results)),
            'average_duration': sum(r['duration'] for r in test_results) / total_tests,
            'detailed_results': test_results
        }
        
        # Save report
        with open(f"test_reports/automated_test_{int(time.time())}.json", "w") as f:
            json.dump(report, f, indent=2)
        
        # Log summary
        log_info(f"Test run complete: {successful_tests}/{total_tests} tests passed ({success_rate:.1%})")
        
        return report
```

## Regression Detection

### Behavior Baseline Tracking
```python
class RegressionDetector:
    """Detect behavioral regressions across versions"""
    
    def __init__(self):
        self.baseline_behaviors = {}
        self.regression_threshold = 0.8  # 20% degradation triggers alert
        
    def establish_baseline(self, version, test_results):
        """Establish performance baseline for a version"""
        baseline_metrics = {}
        for scenario in set(r['scenario'] for r in test_results):
            scenario_results = [r for r in test_results if r['scenario'] == scenario]
            
            baseline_metrics[scenario] = {
                'success_rate': len([r for r in scenario_results if r['success']]) / len(scenario_results),
                'avg_survival_time': sum(r['metrics']['survival_time'] for r in scenario_results) / len(scenario_results),
                'avg_action_diversity': sum(r['metrics']['action_diversity'] for r in scenario_results) / len(scenario_results)
            }
        
        self.baseline_behaviors[version] = baseline_metrics
        log_info(f"Baseline established for version {version}")
    
    def check_for_regressions(self, current_version, test_results):
        """Compare current results against baseline"""
        if not self.baseline_behaviors:
            log_warning("No baseline established - cannot detect regressions")
            return []
        
        # Use most recent baseline
        baseline_version = max(self.baseline_behaviors.keys())
        baseline = self.baseline_behaviors[baseline_version]
        
        regressions = []
        
        for scenario in set(r['scenario'] for r in test_results):
            if scenario not in baseline:
                continue
            
            scenario_results = [r for r in test_results if r['scenario'] == scenario]
            current_metrics = {
                'success_rate': len([r for r in scenario_results if r['success']]) / len(scenario_results),
                'avg_survival_time': sum(r['metrics']['survival_time'] for r in scenario_results) / len(scenario_results),
                'avg_action_diversity': sum(r['metrics']['action_diversity'] for r in scenario_results) / len(scenario_results)
            }
            
            # Check for regressions
            for metric_name, current_value in current_metrics.items():
                baseline_value = baseline[scenario][metric_name]
                if baseline_value > 0:
                    ratio = current_value / baseline_value
                    if ratio < self.regression_threshold:
                        regressions.append({
                            'scenario': scenario,
                            'metric': metric_name,
                            'baseline_value': baseline_value,
                            'current_value': current_value,
                            'degradation': (1 - ratio) * 100  # Percentage degradation
                        })
        
        if regressions:
            log_warning(f"Regressions detected in version {current_version}:")
            for reg in regressions:
                log_warning(f"  {reg['scenario']}.{reg['metric']}: {reg['degradation']:.1f}% degradation")
        
        return regressions
```

This testing framework maintains strict black-box principles while providing comprehensive behavior analysis through observable MUD interactions only.
