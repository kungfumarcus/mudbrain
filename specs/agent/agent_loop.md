# Agent Loop Specification

## Summary
Graph-PPO agent execution loop: observe MUD events → build graph → Graph-PPO decision → execute action.

**Loop phases:** observe, graph construction, decide, act, store experience (250ms cycle)

## Agent State
Agent maintains minimal state between loop iterations:

### Current Graph State
- DGL graph representing current game situation
- Node features from sentence transformer embeddings
- Built fresh each cycle from recent MUD events
- No persistent accumulation - Neo4j handles long-term memory

### Graph-PPO Model
- GraphPolicyNetwork and GraphValueNetwork (DGL-based)
- Experience buffer storing graph experiences
- Updated when agent chooses `train(steps)` meta-action
- Individual Neo4j graph database for persistent memory

## Loop

### Observe (fast ~5ms)
```python
# Get recent MUD output
mud_text = receive_from_mud()

# Parse to semantic events
semantic_events = parse_mud_text(mud_text)
# → [{"type": "entity", "name": "orc", "properties": {"hostility": "hostile"}}, ...]
```

### Graph Construction (fast ~10ms)
```python
# Build DGL graph from semantic events
graph, entities = build_graph_from_events(semantic_events)

# Generate node features via sentence transformer
node_features = encode_node_features(entities, sentence_transformer)

# Augment with relevant memory from Neo4j (optional)
enhanced_graph = augment_with_memory(graph, neo4j_session, agent_id)
```

### Decide (fast ~15ms)
```python
# Graph-PPO decision
action_logits = agent.policy_network(graph, node_features)
value_estimate = agent.value_network(graph, node_features)

# Sample action
action_probs = F.softmax(action_logits, dim=-1)
action_index = torch.multinomial(action_probs, 1)
semantic_action = SEMANTIC_ACTIONS[action_index]
# → "attack(target)" or "train(50_steps)"
```

### Act (fast ~5ms)
```python
# Generate DSL output for human readability
dsl_output = generate_dsl_output(graph, node_features, semantic_action, context)

# Translate semantic action to MUD command
if semantic_action != "train(steps)":  # Not a meta-action
    mud_command = translate_to_mud_command(semantic_action, context)
    send_to_mud(mud_command)
else:
    # Handle training meta-action
    agent.train(steps=50)
```

### Store Experience (fast ~5ms)
```python
# Store experience for PPO training
experience = GraphExperience(
    graph=graph,
    node_features=node_features,
    action=action_index,
    action_logprob=torch.log(action_probs[action_index]),
    reward=0,  # Will be updated when reward is observed
    value=value_estimate,
    done=False
)
agent.experience_buffer.store(experience)

# Update Neo4j with semantic events and action
if not semantic_action.startswith("train"):
    store_experience(neo4j_session, agent_id, semantic_events, semantic_action, 0)
```

### Wait & Reward Processing
```python
# Wait for MUD response (250ms total cycle time)
time.sleep(0.250 - elapsed_time)

# When reward signal is received, update last experience
def on_reward_received(reward):
    agent.experience_buffer.update_last_reward(reward)
    
    # Update Neo4j memory
    if last_action != "train":
        update_strategy_effectiveness(neo4j_session, agent_id, last_action, reward)
```

## Performance Characteristics
- **Total cycle time**: ~250ms (35ms processing + 215ms wait)
- **Graph construction**: O(entities + relationships) - typically small
- **Graph-PPO forward pass**: O(nodes × hidden_dim) - very fast
- **Memory footprint**: Minimal - graphs rebuilt each cycle
- **Neo4j queries**: Async, cached, minimal impact on cycle time

This loop enables real-time Graph-PPO decision making while maintaining persistent semantic memory through Neo4j.
