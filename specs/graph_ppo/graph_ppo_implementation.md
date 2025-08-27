# Graph-PPO Implementation Specification

## Overview
Graph-enhanced PPO implementation using DGL for graph neural networks and sentence transformers for semantic understanding.

## Data Structures

### Graph Representation
```python
# DGL Graph Structure
graph = dgl.graph((source_nodes, dest_nodes))
# Nodes: entities in the current game state
# Edges: relationships between entities

# Node Types
NODE_TYPES = {
    "player": 0,     # The agent itself
    "npc": 1,        # Non-player characters  
    "enemy": 2,      # Hostile entities
    "item": 3,       # Objects and equipment
    "location": 4,   # Rooms and areas
    "action": 5      # Recent actions/events
}

# Edge Types  
EDGE_TYPES = {
    "has": 0,        # entity has item
    "in": 1,         # entity in location
    "attacks": 2,    # entity attacks target
    "near": 3,       # spatial proximity
    "caused": 4      # action caused effect
}
```

### Node Features
```python
# Node features from sentence transformers
node_features = torch.tensor([
    sentence_transformer.encode("player warrior healthy"),     # Player node
    sentence_transformer.encode("orc enemy attacking"),       # Enemy node  
    sentence_transformer.encode("sword weapon sharp"),        # Item node
    sentence_transformer.encode("forest location dark"),      # Location node
])
# Shape: [num_nodes, embedding_dim] typically [N, 384]
```

### Experience Structure
```python
@dataclass
class GraphExperience:
    graph: dgl.DGLGraph           # Game state as graph
    node_features: torch.Tensor   # Sentence transformer embeddings
    action: int                   # Action taken
    action_logprob: float         # Log probability of action
    reward: float                 # Reward received
    value: float                  # Value estimate
    done: bool                    # Episode termination
```

## Network Architectures

### GraphPolicyNetwork
```python
class GraphPolicyNetwork(nn.Module):
    def __init__(self, feature_dim=384, hidden_dim=128, num_actions=10):
        super().__init__()
        self.conv1 = SAGEConv(feature_dim, hidden_dim)
        self.conv2 = SAGEConv(hidden_dim, hidden_dim)
        self.action_head = nn.Linear(hidden_dim, num_actions)
        
    def forward(self, graph, node_features):
        # Graph convolutions
        h = F.relu(self.conv1(graph, node_features))
        h = F.relu(self.conv2(graph, h))
        
        # Global graph embedding via mean pooling
        graph_embedding = dgl.mean_nodes(graph, h)
        
        # Action logits
        action_logits = self.action_head(graph_embedding)
        return action_logits
```

### GraphValueNetwork  
```python
class GraphValueNetwork(nn.Module):
    def __init__(self, feature_dim=384, hidden_dim=128):
        super().__init__()
        self.conv1 = SAGEConv(feature_dim, hidden_dim)
        self.conv2 = SAGEConv(hidden_dim, hidden_dim)
        self.value_head = nn.Linear(hidden_dim, 1)
        
    def forward(self, graph, node_features):
        # Graph convolutions
        h = F.relu(self.conv1(graph, node_features))
        h = F.relu(self.conv2(graph, h))
        
        # Global graph embedding
        graph_embedding = dgl.mean_nodes(graph, h)
        
        # State value estimate
        value = self.value_head(graph_embedding)
        return value
```

## Layer Mapping

### Input Processing Layer
```
MUD Text → Semantic Events → Graph Construction → Node Features
```
- **MUD Parser**: Extract entities and relationships from game text
- **Graph Builder**: Create DGL graph from semantic events  
- **Feature Encoder**: Generate node embeddings via sentence transformers

### Graph Neural Network Layer
```
DGL Graph + Node Features → SAGEConv → Graph Embedding
```
- **SAGEConv Layers**: Aggregate neighbor information for each node
- **Global Pooling**: Convert variable-size graphs to fixed embeddings
- **Separate Networks**: Policy and value networks process same graph

### Output Layer
```
Graph Embedding → Linear Layers → Action Logits / Value Estimates
```
- **Action Head**: Output probability distribution over available actions
- **Value Head**: Single scalar value estimate for current state

### Experience Management
```
Graph Experiences → Batch → DGL Batch → PPO Update
```
- **Individual Storage**: Each experience contains full graph state
- **Batching**: DGL handles variable graph sizes in batches
- **PPO Training**: Standard advantage/loss computation on batched data

## Neo4j Integration

### Agent Graph Storage
```python
# Each agent maintains separate graph in Neo4j
agent_id = "agent_123"
session.run("""
    MERGE (a:Agent {id: $agent_id})
    MERGE (e:Entity {name: $entity_name, type: $entity_type})
    MERGE (a)-[r:OBSERVED {timestamp: $timestamp}]->(e)
    SET r.context = $context
""", agent_id=agent_id, entity_name="orc", entity_type="enemy")
```

### Memory Retrieval
```python
# Retrieve relevant past experiences for current situation
similar_contexts = session.run("""
    MATCH (a:Agent {id: $agent_id})-[r:OBSERVED]->(e:Entity)
    WHERE e.type = $current_entity_type
    RETURN e, r.context, r.timestamp
    ORDER BY r.timestamp DESC LIMIT 10
""", agent_id=agent_id, current_entity_type="enemy")
```

This specification provides the concrete data structures and layer mappings needed to reproduce the Graph-PPO implementation functionally.
