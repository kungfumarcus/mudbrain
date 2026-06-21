# Agent Seeding Specification

## Purpose
Defines how initial agent population is created and basic survival behaviors are established.

## Initial Population Strategy
All agents start with identical PPO model architecture but random weights:

### PPO Model Setup
```python
def create_seed_agent():
    model = SemanticPPO(
        event_encoder_dim=384,
        behavioral_modules={
            'combat': 128,
            'exploration': 128, 
            'social': 64,
            'resource': 64,
            'meta': 32
        }
    )
    
    # Random weight initialization
    model.apply(init_weights_xavier)
    
    # Basic reward preferences (slight bias toward survival)
    model.reward_weights = {
        'survival': 1.2,     # Slightly favor staying alive
        'exploration': 1.0,  # Neutral exploration
        'combat': 0.8,       # Slightly avoid combat initially
        'social': 0.5        # Low social priority initially
    }
    
    return model
```

## Basic Survival Behavior Emergence
Rather than hard-coding DSL rules, agents learn survival through:

### Initial Action Biases
```python
# Slight bias toward survival actions in initial policy
survival_action_boost = {
    "move(me, *)": +0.1,           # Encourage movement/exploration
    "get(me, healing_potion)": +0.3, # Strongly favor healing items
    "use(me, healing_potion)": +0.5, # Very strong healing bias
    "attack(me, *)": -0.2,         # Discourage combat initially
    "train(me, *)": +0.1           # Slight training encouragement
}
```

### Reward Shaping for Survival
```python
# Enhanced rewards for basic survival
survival_rewards = {
    "death": -10,              # Strong death penalty
    "damage_taken": -1,        # Avoid taking damage
    "healing": +2,             # Reward healing
    "new_room": +0.5,          # Encourage exploration
    "item_collected": +1,      # Reward resource gathering
}
```

## Seeding Process
1. **Create Population**: 100+ agents with identical architecture, random weights
2. **Survival Bias**: Apply initial action biases favoring survival
3. **Launch Competition**: Let agents learn through trial and error
4. **Natural Selection**: Replace dead agents with genetic crossover of survivors

## Expected Learning Progression
- **Minutes 1-10**: Random thrashing, occasional lucky survival
- **Minutes 10-60**: Basic movement patterns, healing discovery
- **Hours 1-6**: Combat avoidance, resource prioritization
- **Hours 6-24**: Tactical combat, area knowledge, meta-learning

## Evolution Through Genetic Crossover
```python
def create_offspring(parent1, parent2):
    # Inherit behavioral modules from successful parents
    child = behavioral_crossover(parent1.ppo_model, parent2.ppo_model)
    
    # Fresh experience buffer (no inherited memories)
    child.experience_buffer = []
    
    # Slight mutation for diversity
    mutate_weights(child, mutation_rate=0.05)
    
    return child
```

## Success Metrics
- **Initial Survival**: >50% agents survive first 5 minutes
- **Learning Evidence**: Average survival time increases over first hour
- **Behavioral Diversity**: Agents develop different survival strategies
- **Meta-Learning**: Agents discover when to use `train()` action effectively
- Population should diversify through PPO learning differences
