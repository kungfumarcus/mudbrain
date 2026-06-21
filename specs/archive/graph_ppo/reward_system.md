# Simple Reward System

## Overview
Straightforward +1/-1 reward system with damage value scaling for PPO learning.

## Core Reward Principles
- **Binary outcomes**: Most actions get +1 (success) or -1 (failure)
- **Damage scaling**: Use actual damage values when available
- **Immediate feedback**: Rewards assigned as soon as outcome is observed
- **No complex weighting**: Keep system simple and interpretable

## Reward Categories

### Survival Rewards
```python
survival_rewards = {
    "agent_dies": -1,              # Death is always bad
    "agent_takes_damage": lambda dmg: -dmg/10,  # Scale damage to reasonable reward
    "agent_heals": lambda heal: heal/20,        # Reward healing
    "agent_levels_up": +1,         # Character progression
    "agent_gains_experience": +1   # Learning progress
}
```

### Combat Rewards
```python
combat_rewards = {
    "attack_hits": +1,             # Successful attacks
    "attack_misses": -1,           # Failed attacks
    "enemy_dies": +1,              # Killing enemies
    "deal_damage": lambda dmg: dmg/10,  # Reward proportional to damage dealt
    "critical_hit": +1,            # Bonus for critical hits
    "successful_flee": +1,         # Escaping danger
    "failed_flee": -1              # Failed escape attempts
}
```

### Exploration Rewards
```python
exploration_rewards = {
    "enter_new_room": +1,          # Discovering new areas
    "revisit_room": 0,             # Neutral for backtracking
    "find_exit": +1,               # Finding new paths
    "movement_succeeds": +1,       # Successful movement
    "movement_blocked": -1,        # Blocked movement
}
```

### Resource Management
```python
resource_rewards = {
    "get_item_success": +1,        # Successfully picking up items
    "get_item_fail": -1,           # Failed item pickup
    "use_item_success": +1,        # Successfully using items
    "use_item_fail": -1,           # Failed item use
    "find_valuable_item": +1,      # Discovering good items
    "lose_item": -1                # Dropping or losing items
}
```

### Social Interaction
```python
social_rewards = {
    "successful_communication": +1,  # Message delivered
    "communication_ignored": 0,      # Neutral if no response
    "helpful_information_shared": +1, # Giving useful info
    "received_help": +1              # Getting help from others
}
```

### Meta-Learning (Training Actions)
```python
meta_rewards = {
    "training_improves_performance": +1,   # Training leads to better outcomes
    "training_no_effect": 0,               # No measurable improvement
    "training_while_in_danger": -1,        # Poor timing for training
    "training_in_safe_location": +1        # Good timing for training
}
```

## Reward Implementation

### Real-Time Reward Assignment
```python
class RewardTracker:
    def __init__(self):
        self.action_history = []
        self.pending_rewards = []
    
    def track_action(self, agent_id, semantic_command, mud_output):
        """Store action and assign immediate reward based on outcome"""
        
        reward = self.calculate_immediate_reward(semantic_command, mud_output)
        
        self.action_history.append({
            'agent_id': agent_id,
            'action': semantic_command,
            'timestamp': time.now(),
            'reward': reward,
            'mud_output': mud_output
        })
        
        return reward
    
    def calculate_immediate_reward(self, action, mud_response):
        """Parse MUD output to determine action outcome and reward"""
        
        # Death detection
        if any(phrase in mud_response.lower() for phrase in 
               ["you are dead", "you have died", "you are killed"]):
            return -1
        
        # Damage detection
        damage_match = re.search(r'you (?:take|receive) (\d+) (?:damage|hit points)', 
                                mud_response.lower())
        if damage_match:
            damage = int(damage_match.group(1))
            return -damage / 10  # Scale damage to reasonable reward magnitude
        
        # Healing detection
        heal_match = re.search(r'you (?:heal|recover|gain) (\d+) (?:hit points|health)', 
                              mud_response.lower())
        if heal_match:
            healing = int(heal_match.group(1))
            return healing / 20  # Scale healing reward
        
        # Combat success
        if any(phrase in mud_response.lower() for phrase in
               ["you hit", "you attack", "you strike"]):
            return +1
        
        # Combat failure  
        if any(phrase in mud_response.lower() for phrase in
               ["you miss", "you fail to hit", "your attack fails"]):
            return -1
        
        # Movement success
        if self.is_movement_action(action) and self.movement_succeeded(mud_response):
            return +1
        
        # Movement failure
        if self.is_movement_action(action) and self.movement_failed(mud_response):
            return -1
        
        # Default: neutral outcome
        return 0
    
    def is_movement_action(self, action):
        return action.startswith("move(me,")
    
    def movement_succeeded(self, mud_response):
        # Check for room description or successful movement indicators
        return len(mud_response) > 50 and not any(fail in mud_response.lower() 
                                                 for fail in ["can't go", "blocked", "no exit"])
    
    def movement_failed(self, mud_response):
        return any(fail in mud_response.lower() 
                  for fail in ["can't go", "blocked", "no exit", "door is closed"])
```

### Delayed Reward Processing
```python
def process_delayed_rewards(self):
    """Handle rewards for actions with delayed outcomes"""
    
    # Check for level ups in recent history
    for agent_id in active_agents:
        if agent_gained_level_recently(agent_id):
            self.assign_delayed_reward(agent_id, +1, "level_up")
    
    # Check for successful exploration (new area discovery)
    for agent_id in active_agents:
        new_rooms = count_new_rooms_discovered(agent_id, last_check_time)
        if new_rooms > 0:
            self.assign_delayed_reward(agent_id, new_rooms, "exploration")
```

## Training Integration

### PPO Experience Storage
```python
def store_experience_with_reward(agent, action, reward, next_state):
    """Add experience to PPO training buffer with calculated reward"""
    
    experience = {
        'state': agent.current_state,
        'action': action,
        'reward': reward,
        'next_state': next_state,
        'done': reward == -1,  # Episode ends on death
        'timestamp': time.now()
    }
    
    agent.ppo_model.experience_buffer.append(experience)
    
    # Trigger training if buffer is full and agent chooses to train
    if len(agent.ppo_model.experience_buffer) >= 50:
        agent.ppo_model.training_ready = True
```

### Reward Normalization
```python
def normalize_rewards(experiences):
    """Optional reward normalization for stable PPO training"""
    
    rewards = [exp['reward'] for exp in experiences]
    
    if len(rewards) > 1:
        mean_reward = sum(rewards) / len(rewards)
        std_reward = (sum((r - mean_reward)**2 for r in rewards) / len(rewards)) ** 0.5
        
        if std_reward > 0:
            for exp in experiences:
                exp['normalized_reward'] = (exp['reward'] - mean_reward) / std_reward
        else:
            # All rewards identical, no normalization needed
            for exp in experiences:
                exp['normalized_reward'] = exp['reward']
    
    return experiences
```

## Performance Monitoring

### Reward Analytics
```python
def analyze_reward_patterns():
    """Track reward distribution for system tuning"""
    
    recent_rewards = get_recent_rewards(hours=1)
    
    analytics = {
        'total_rewards': len(recent_rewards),
        'positive_rewards': len([r for r in recent_rewards if r > 0]),
        'negative_rewards': len([r for r in recent_rewards if r < 0]),
        'average_reward': sum(recent_rewards) / len(recent_rewards),
        'reward_distribution': calculate_distribution(recent_rewards)
    }
    
    return analytics
```

This simple reward system provides clear feedback to agents while remaining easy to understand and debug. The binary nature with damage scaling gives agents straightforward learning signals without complex reward engineering.
