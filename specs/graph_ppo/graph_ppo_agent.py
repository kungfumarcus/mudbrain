# PyTorch imports for neural networks and PPO functionality
import torch
import torch.nn.functional as F
# Import our custom graph-based policy and value networks
from graphppo.graph_ppo_networks import GraphPolicyNetwork, GraphValueNetwork

# PPO Agent that uses graph neural networks instead of standard MLPs
class GraphPPOAgent:
    def __init__(self, in_feats, hidden_size, num_actions, lr=3e-4):
        """
        Initialize the Graph-PPO agent with policy and value networks.
        in_feats: Dimensionality of node features (e.g., from sentence transformers)
        hidden_size: Hidden layer size for the GNN layers
        num_actions: Number of possible actions in the environment
        lr: Learning rate for the optimizer
        """
        # Policy network: takes graph and outputs action probabilities
        self.policy_net = GraphPolicyNetwork(in_feats, hidden_size, num_actions)
        # Value network: takes graph and outputs value estimate
        self.value_net = GraphValueNetwork(in_feats, hidden_size)
        # Single optimizer for both networks (common in PPO)
        self.optimizer = torch.optim.Adam(
            list(self.policy_net.parameters()) + list(self.value_net.parameters()), lr=lr)
        # PPO hyperparameters
        self.clip_epsilon = 0.2  # Clipping parameter for PPO objective
        self.value_coef = 0.5    # Coefficient for value loss in total loss

    def select_action(self, graph, node_features):
        """
        Select an action given the current graph state.
        graph: DGLGraph representing current environment/events
        node_features: Feature vectors for each node in the graph
        Returns: (action_index, log_probability_of_action)
        """
        # Get action logits from policy network
        action_logits = self.policy_net(graph, node_features)
        # Create categorical distribution over actions
        action_dist = torch.distributions.Categorical(logits=action_logits)
        # Sample an action from the distribution
        action = action_dist.sample()
        # Calculate log probability of the sampled action (needed for PPO)
        logprob = action_dist.log_prob(action)
        return action.item(), logprob

    def evaluate(self, graph, node_features, action):
        """
        Evaluate a specific action in a given state (used during training).
        graph: DGLGraph representing the state
        node_features: Feature vectors for graph nodes
        action: The action to evaluate
        Returns: (log_probability, entropy, value_estimate)
        """
        # Get action logits from policy network
        action_logits = self.policy_net(graph, node_features)
        # Create categorical distribution
        action_dist = torch.distributions.Categorical(logits=action_logits)
        # Calculate log probability of the given action
        logprob = action_dist.log_prob(action)
        # Calculate entropy (used for exploration bonus in loss)
        entropy = action_dist.entropy()
        # Get value estimate from value network
        value = self.value_net(graph, node_features)
        return logprob, entropy, value

    def compute_loss(self, graphs, node_features, actions, old_logprobs, returns, advantages):
        """
        Compute the PPO loss for a batch of experiences.
        graphs: Batched DGL graphs
        node_features: Batched node features
        actions: Actions taken in each state
        old_logprobs: Log probabilities from the old policy (for clipping)
        returns: Discounted rewards (targets for value function)
        advantages: Advantage estimates (how good each action was)
        Returns: total_loss (policy_loss + value_loss - entropy_bonus)
        """
        # Forward pass through both networks
        action_logits = self.policy_net(graphs, node_features)
        action_dist = torch.distributions.Categorical(logits=action_logits)
        new_logprobs = action_dist.log_prob(actions)
        entropy = action_dist.entropy().mean()
        values = self.value_net(graphs, node_features).squeeze(-1)

        # PPO policy loss with clipping
        ratio = torch.exp(new_logprobs - old_logprobs)  # Probability ratio
        surr1 = ratio * advantages  # Unclipped objective
        surr2 = torch.clamp(ratio, 1 - self.clip_epsilon, 1 + self.clip_epsilon) * advantages  # Clipped objective
        policy_loss = -torch.min(surr1, surr2).mean()  # Take minimum (more conservative)
        
        # Value function loss (mean squared error)
        value_loss = F.mse_loss(values, returns)
        
        # Total loss: policy loss + value loss - entropy bonus (for exploration)
        total_loss = policy_loss + self.value_coef * value_loss - 0.01 * entropy
        return total_loss
