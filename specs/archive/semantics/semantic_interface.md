# Semantic Interface Specification

## Overview
Interface layer that converts between MUD text and Graph-PPO semantic representations, with DSL generation for human readability.

## Input Processing

### MUD Text → Semantic Events
```python
# Input: Raw MUD server output
mud_text = "A fierce orc attacks you with a rusty sword! You take 15 damage."

# Output: Structured semantic events
semantic_events = [
    {
        "type": "entity",
        "name": "orc", 
        "properties": {"hostility": "hostile", "state": "attacking"}
    },
    {
        "type": "entity",
        "name": "sword",
        "properties": {"condition": "rusty", "type": "weapon"}
    },
    {
        "type": "relationship",
        "relation": "has",
        "source": "orc",
        "target": "sword"
    },
    {
        "type": "action",
        "action": "attacks",
        "source": "orc", 
        "target": "player"
    },
    {
        "type": "effect",
        "effect": "damage",
        "target": "player",
        "amount": 15
    }
]
```

### Graph Construction
```python
def build_graph_from_events(semantic_events):
    graph = dgl.graph()
    entities = []
    relationships = []
    
    # Extract entities and relationships
    for event in semantic_events:
        if event["type"] == "entity":
            entities.append(event)
        elif event["type"] == "relationship":
            relationships.append(event)
    
    # Build DGL graph
    node_ids = {entity["name"]: idx for idx, entity in enumerate(entities)}
    edges = [(node_ids[rel["source"]], node_ids[rel["target"]]) 
             for rel in relationships if rel["source"] in node_ids and rel["target"] in node_ids]
    
    if edges:
        src, dst = zip(*edges)
        graph = dgl.graph((src, dst))
    
    return graph, entities
```

### Feature Encoding
```python
def encode_node_features(entities, sentence_transformer):
    # Generate descriptive text for each entity
    descriptions = []
    for entity in entities:
        props = entity["properties"]
        desc = f"{entity['name']} {' '.join(props.values())}"
        descriptions.append(desc)
    
    # Encode with sentence transformer
    node_features = sentence_transformer.encode(descriptions)
    return torch.tensor(node_features)
```

## Output Processing

### Graph-PPO → Semantic Actions
```python
# Graph-PPO outputs action index
action_index = 3

# Map to semantic action
SEMANTIC_ACTIONS = [
    "move(north)", "move(south)", "move(east)", "move(west)",
    "attack(target)", "defend()", "flee()", "use_item(potion)",
    "say(message)", "train(steps)"
]

semantic_action = SEMANTIC_ACTIONS[action_index]
```

### DSL Generation (Human Readable)
```python
def generate_dsl_output(graph, node_features, action, context):
    # Simple template-based DSL for human readability
    entities = extract_entity_names(graph, node_features)
    conditions = analyze_graph_conditions(graph, node_features)
    
    dsl_output = f"""
    // Agent Decision Context
    entities_present: {entities}
    conditions: {conditions}
    
    // Decision Logic
    if ({conditions[0]}) {{
        {action}
    }}
    
    // Reasoning: Graph attention focused on {get_key_entities(graph)}
    """
    
    return dsl_output
```

### Semantic Action → MUD Commands
```python
def translate_to_mud_command(semantic_action, context):
    # Simple mapping from semantic to MUD syntax
    translations = {
        "move(north)": "north",
        "move(south)": "south", 
        "attack(target)": f"kill {context['target_name']}",
        "defend()": "defend",
        "flee()": "flee",
        "use_item(potion)": "quaff potion",
        "say(message)": f"say {context['message']}",
        "train(steps)": None  # Meta-action, handled internally
    }
    
    return translations.get(semantic_action, "look")
```

## Integration Flow

### Complete Processing Pipeline
```python
def process_mud_interaction(mud_text, agent):
    # 1. Parse MUD text
    semantic_events = parse_mud_text(mud_text)
    
    # 2. Build graph representation
    graph, entities = build_graph_from_events(semantic_events)
    node_features = encode_node_features(entities, sentence_transformer)
    
    # 3. Graph-PPO decision
    action_logits = agent.policy_network(graph, node_features)
    action_index = torch.multinomial(F.softmax(action_logits, dim=-1), 1)
    semantic_action = SEMANTIC_ACTIONS[action_index]
    
    # 4. Generate DSL for human readability
    dsl_output = generate_dsl_output(graph, node_features, semantic_action, {})
    
    # 5. Translate to MUD command
    mud_command = translate_to_mud_command(semantic_action, extract_context(entities))
    
    return {
        "semantic_action": semantic_action,
        "dsl_output": dsl_output,
        "mud_command": mud_command,
        "graph_data": (graph, node_features)
    }
```

## Reward Integration
```python
def calculate_reward(action_result, previous_state, new_state):
    # Simple +1/-1 system with damage scaling
    if action_result["type"] == "success":
        return +1
    elif action_result["type"] == "failure":
        return -1
    elif action_result["type"] == "damage_dealt":
        return action_result["damage"] / 10.0
    elif action_result["type"] == "damage_taken":
        return -action_result["damage"] / 10.0
    elif action_result["type"] == "death":
        return -1
    elif action_result["type"] == "level_up":
        return +1
    else:
        return 0
```

This interface provides clean separation between MUD-specific text processing and Graph-PPO reasoning, while generating human-readable DSL output for interpretability.
