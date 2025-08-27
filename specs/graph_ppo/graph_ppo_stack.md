# Graph-PPO Stack Architecture

## Core Graph-PPO Capabilities

**Graph-enhanced Proximal Policy Optimization provides:**
- **Relational Policy Learning** - Actions based on entity relationships, not just individual observations
- **Graph-aware Value Estimation** - Understands how entity relationships affect state value
- **Experience Replay** - Learn from past graph-structured experiences
- **Stable Training** - Maintains PPO's proven stability with graph enhancements
- **Semantic Understanding** - Leverages pre-trained sentence transformers for semantic similarity

**What Graph-PPO excels at:**
- **Relational Reasoning** - Understanding how entities interact and relate
- **Variable Structure** - Handles changing numbers of entities and relationships
- **Semantic Similarity** - Recognizes similar situations across different contexts
- **Multi-entity Coordination** - Reasoning about multiple entities simultaneously

**What Graph-PPO still needs help with:**
- **Long-term Memory** - Solved via Neo4j persistent graph storage
- **Semantic Grounding** - Solved via sentence transformer embeddings

## Graph-PPO Stack Components

### 1. Graph Construction (From MUD Events)
- **Purpose**: Convert semantic events into DGL graph objects
- **Input**: Parsed MUD events (entities, relationships, actions)
- **Output**: DGL graph with node features from sentence transformers
- **Integration**: Replaces traditional state vector construction

### 2. Graph Neural Networks (DGL Implementation)
- **Policy Network**: GraphPolicyNetwork using SAGEConv layers
- **Value Network**: GraphValueNetwork using SAGEConv layers  
- **Benefits**: Handles relational reasoning PPO can't manage with MLPs
- **Integration**: Direct replacement for standard PPO networks

### 3. Persistent Graph Memory (Neo4j)
- **Purpose**: Store long-term semantic relationships and world knowledge
- **Benefit**: Agents remember entity relationships across sessions
- **Integration**: Augments short-term PPO experience buffer
- **Example**: Remembering "sword effectiveness against orcs" across multiple encounters

## Stack Integration Architecture

```
MUD Text → Semantic Events → Graph Construction → Graph-PPO → Semantic Actions → DSL Output → MUD Commands
                                    ↓                           ↑
                               Neo4j Graph ←→ DGL Graph ←→ Experience Buffer
```

### Data Flow Example
```python
# Input: MUD server output
mud_text = "A fierce orc attacks you with a rusty sword!"

# Semantic event extraction
events = [
    ("entity", "orc", {"type": "enemy", "state": "attacking"}),
    ("entity", "sword", {"type": "weapon", "condition": "rusty"}),
    ("relationship", "has", ("orc", "sword")),
    ("action", "attacks", ("orc", "player"))
]

# Graph construction with DGL
import dgl
graph = dgl.graph(([0, 1], [1, 2]))  # orc->sword, sword->player
node_features = sentence_transformer.encode([
    "fierce orc attacking",
    "rusty sword weapon", 
    "player being attacked"
])

# Graph-PPO decision
action_logits = policy_network(graph, node_features)
action = select_action(action_logits)  # e.g., "flee" or "defend"

# DSL generation for human readability
dsl_output = f"if (enemy_attacking and weapon_condition=='rusty') then {action}"
```

### Key Architectural Changes
- **State Representation**: DGL graphs replace flat observation vectors
- **Policy/Value Networks**: Graph neural networks replace standard MLPs  
- **Memory**: Neo4j provides persistent graph storage beyond PPO experience buffer
- **Output**: Generate human-readable DSL showing decision logic

# Step 1: DSL parsing to semantic events
semantic_events = dsl_parser.parse(mud_text)
# → ["here(orc:hostile)", "has(orc, sword:rusty)", "action(orc, attack, me)"]

# Step 2: Enhanced processing
embeddings = sentence_transformer.encode(semantic_events)
graph = build_semantic_graph(semantic_events)
graph_features = gnn.process(graph)

# Step 3: PPO decision
ppo_input = combine(embeddings, graph_features)
action_logits, value = ppo_model(ppo_input)
semantic_command = sample_action(action_logits)
# → "attack(me, orc)"

# Step 4: DSL translation to MUD
mud_command = dsl_translator.to_mud(semantic_command)
# → "kill orc"
send_to_mud(mud_command)
```

## DSL as Semantic Interface
- **Input DSL**: Parses raw MUD text into semantic events
- **Output DSL**: Translates semantic commands to MUD syntax
- **Common Language**: GNN and PPO operate in semantic space
- **No Code Generation**: DSL is translation layer, not programming language

## Implementation Strategy

**Single MVP Phase**: All components integrated together
- Sentence Transformers for semantic understanding
- GNN for relational reasoning
- Classical Planner for goal achievement
- No phased rollout - build complete stack

## Resource Requirements

**Complete MVP Stack**: ~350MB per agent
- Base PPO: ~100MB model, moderate CPU
- Sentence Transformers: +100MB, minimal overhead
- GNN: +100MB, moderate GPU/CPU
- Classical Planner: +50MB, fast execution

**Total**: Manageable within 512MB container limits
