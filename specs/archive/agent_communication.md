# Agent Communication Specification

## Communication as PPO Action
Agents can choose to communicate using semantic commands:

```python
# Communication actions in PPO action space
communication_actions = [
    "say(me, message)",              # Public broadcast
    "tell(me, target_player, message)", # Private message
    "emote(me, action)",             # Emotional expression
]
```

## Semantic Message Content
When agents choose to communicate, they can share semantic information:

```python
# Example communications
examples = [
    "say(me, 'danger north')",        # Warning about threats
    "say(me, 'healing potions east')", # Resource sharing
    "tell(me, bob, 'follow me')",     # Coordination
    "emote(me, 'waves friendly')",    # Social signaling
]
```

## Learning to Communicate
Agents must learn when communication is beneficial:

### Communication Rewards
```python
communication_rewards = {
    "helpful_warning_saves_life": +5,     # Rewarded when warnings help others
    "resource_sharing_used": +2,          # Positive when others use shared info
    "successful_coordination": +3,        # Reward for successful teamwork
    "spam_ignored": -1,                   # Penalty for excessive communication
}
```

### Meta-Learning Communication Strategies
```python
# Agents learn through experience when to communicate
def evaluate_communication_effectiveness(agent):
    # Track outcomes of communication attempts
    if recent_communication_led_to_positive_outcome():
        return +1  # Encourage similar future communication
    elif communication_was_ignored():
        return -0.1  # Slight discouragement
    else:
        return 0  # Neutral
```

## Emergent Communication Behaviors
Expected evolution of communication patterns:

1. **Random Phase**: Agents communicate randomly, mostly ignored
2. **Discovery Phase**: Some agents discover communication benefits
3. **Learning Phase**: Successful communicators replicated via genetic crossover
4. **Emergent Cooperation**: Complex coordination strategies develop

## No Direct Knowledge Sharing
- Agents cannot directly share PPO model weights or experiences
- Communication is limited to natural language via MUD chat
- Knowledge transfer happens through genetic crossover, not communication
- Social learning emerges from observed behaviors, not explicit teaching

## Implementation Notes
```python
# Communication is just another semantic action
def handle_communication_action(semantic_command):
    if semantic_command.startswith("say(me,"):
        message = extract_message(semantic_command)
        broadcast_to_mud(f"say {message}")
    elif semantic_command.startswith("tell(me,"):
        target, message = extract_tell_params(semantic_command)
        send_to_mud(f"tell {target} {message}")
```
