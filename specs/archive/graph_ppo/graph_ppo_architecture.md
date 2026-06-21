# Graph-PPO Architecture Overview

## High-Level Diagram

```
+-------------------+         +---------------------+         +---------------------+
|  MUD Environment  | ----->  |  Graph Construction | ----->  |  DGL Graph Object   |
+-------------------+         +---------------------+         +---------------------+
                                                                      |
                                                                      v
+-------------------+         +---------------------+         +---------------------+
| Node Features     | ----->  | GraphPolicyNetwork  | ----->  |  Action Logits      |
+-------------------+         +---------------------+         +---------------------+
                                                                      |
                                                                      v
+-------------------+         +---------------------+         +---------------------+
|  Action Selection | <-----  |   PPO Agent Logic   | <-----  |  Experience Buffer  |
+-------------------+         +---------------------+         +---------------------+
```

## Architectural Notes

### What Changed from Standard PPO
- **State Representation**: Now a DGL graph + node features, not a flat vector.
- **Policy/Value Networks**: Use GNNs (GraphPolicyNetwork, GraphValueNetwork) instead of MLPs.
- **Experience Buffer**: Stores and batches graphs, not vectors.

### What Stayed the Same
- **PPO Algorithm**: Loss, advantage calculation, and update logic are unchanged.
- **Training Loop**: Experience collection and update steps are the same, just with graph data.

### Integration Points
- **Graph Construction**: Converts MUD semantic events into a DGL graph and node features.
- **Policy/Value Networks**: Take the graph and node features as input, output action logits and value estimates.
- **Experience Buffer**: Collects (graph, node_features, action, logprob, reward, value, done) tuples for PPO updates.
- **PPO Agent Logic**: Handles action selection, evaluation, and loss computation using the graph-based networks.

### Benefits
- **Relationship Awareness**: Graph structure preserves entity relationships for better reasoning.
- **Minimal Code Change**: Only the networks and state representation change; PPO logic is reused.
- **Scalability**: Can handle variable numbers of entities and relationships in the environment.

---

This architecture gives you all the benefits of PPO (stability, sample efficiency) with the added power of graph-based reasoning, using DGL for graph neural networks and minimal changes to the rest of the RL pipeline.
