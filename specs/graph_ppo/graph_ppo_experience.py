
# DGL: Deep Graph Library for graph neural networks
import dgl
# PyTorch for tensor operations
import torch

# Experience buffer for PPO, but adapted for graph-based states
class GraphExperienceBuffer:
    def __init__(self):
        # Store each experience tuple as a list
        # Each entry is a single timestep: (graph, node_features, action, logprob, reward, value, done)
        self.graphs = []           # DGLGraph objects for each step
        self.node_features = []    # Node feature tensors for each graph
        self.actions = []          # Actions taken at each step (int)
        self.logprobs = []         # Log probability of each action (for PPO loss)
        self.rewards = []          # Rewards received at each step
        self.values = []           # Value estimates from the value network
        self.dones = []            # Done flags (episode ended)

    def store(self, graph, node_features, action, logprob, reward, value, done):
        """
        Store a single experience tuple.
        graph: DGLGraph for the current state
        node_features: Tensor of node features for the graph
        action: int, action taken
        logprob: log probability of the action
        reward: float, reward received
        value: value estimate from value network
        done: bool, whether episode ended
        """
        self.graphs.append(graph)
        self.node_features.append(node_features)
        self.actions.append(action)
        self.logprobs.append(logprob)
        self.rewards.append(reward)
        self.values.append(value)
        self.dones.append(done)

    def get(self):
        """
        Retrieve all stored experiences as batched tensors/graphs for PPO update.
        DGL can batch graphs automatically, so we use dgl.batch.
        Node features are concatenated for the batch.
        Returns: batched_graphs, batched_node_features, actions, logprobs, rewards, values, dones
        """
        batched_graphs = dgl.batch(self.graphs)  # Batch all graphs into one big graph
        batched_node_features = torch.cat(self.node_features, dim=0)  # Stack node features
        actions = torch.tensor(self.actions)  # Actions as tensor
        logprobs = torch.stack(self.logprobs)  # Logprobs as tensor
        rewards = torch.tensor(self.rewards, dtype=torch.float32)  # Rewards as tensor
        values = torch.stack(self.values).squeeze(-1)  # Value estimates as tensor
        dones = torch.tensor(self.dones, dtype=torch.float32)  # Done flags as tensor
        return batched_graphs, batched_node_features, actions, logprobs, rewards, values, dones

    def clear(self):
        """
        Clear all stored experiences (for next PPO rollout).
        """
        self.graphs.clear()
        self.node_features.clear()
        self.actions.clear()
        self.logprobs.clear()
        self.rewards.clear()
        self.values.clear()
        self.dones.clear()
