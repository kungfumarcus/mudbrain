
# PyTorch and DGL imports for graph neural networks
import torch
import torch.nn as nn
import torch.nn.functional as F
import dgl
from dgl.nn import SAGEConv

# Policy network for PPO, but using a graph neural network (GNN) instead of a standard MLP
class GraphPolicyNetwork(nn.Module):
    def __init__(self, in_feats, hidden_size, num_actions):
        super().__init__()
        # First graph convolution layer (learns from node neighborhoods)
        self.conv1 = SAGEConv(in_feats, hidden_size, aggregator_type='mean')
        # Second graph convolution layer (deeper relationship learning)
        self.conv2 = SAGEConv(hidden_size, hidden_size, aggregator_type='mean')
        # Final linear layer to produce action logits (one per possible action)
        self.action_head = nn.Linear(hidden_size, num_actions)

    def forward(self, graph, node_features):
        """
        graph: DGLGraph representing the current environment/events
        node_features: Tensor of node feature vectors (one per node)
        Returns: action_logits (unnormalized log-probabilities for each action)
        """
        # Pass node features through first GNN layer
        h = F.relu(self.conv1(graph, node_features))
        # Pass through second GNN layer
        h = F.relu(self.conv2(graph, h))
        # Global mean pooling: aggregate all node embeddings into a single graph embedding
        graph_embedding = dgl.mean_nodes(graph, 'h', h)
        # Map graph embedding to action logits
        action_logits = self.action_head(graph_embedding)
        return action_logits

# Value network for PPO, also using a GNN
class GraphValueNetwork(nn.Module):
    def __init__(self, in_feats, hidden_size):
        super().__init__()
        # First graph convolution layer
        self.conv1 = SAGEConv(in_feats, hidden_size, aggregator_type='mean')
        # Second graph convolution layer
        self.conv2 = SAGEConv(hidden_size, hidden_size, aggregator_type='mean')
        # Final linear layer to produce a scalar value estimate
        self.value_head = nn.Linear(hidden_size, 1)

    def forward(self, graph, node_features):
        """
        graph: DGLGraph representing the current environment/events
        node_features: Tensor of node feature vectors (one per node)
        Returns: value (scalar estimate of expected future reward)
        """
        # Pass node features through first GNN layer
        h = F.relu(self.conv1(graph, node_features))
        # Pass through second GNN layer
        h = F.relu(self.conv2(graph, h))
        # Global mean pooling to get graph-level embedding
        graph_embedding = dgl.mean_nodes(graph, 'h', h)
        # Map graph embedding to value estimate
        value = self.value_head(graph_embedding)
        return value
