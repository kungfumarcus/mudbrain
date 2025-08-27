# Documentation Index

## Core Specifications

### Graph-PPO Implementation
- **[Graph-PPO Architecture](graph_ppo/graph_ppo_architecture.md)** - High-level overview of Graph-PPO approach
- **[Graph-PPO Implementation](graph_ppo/graph_ppo_implementation.md)** - Data structures, networks, and layer mapping  
- **[Graph-PPO Stack](graph_ppo/graph_ppo_stack.md)** - Graph-enhanced PPO capabilities and integration
- **[Reward System](graph_ppo/reward_system.md)** - Simple +1/-1 rewards with damage scaling
- **Implementation Files** in `graph_ppo/`:
  - `graph_ppo_networks.py` - GraphPolicyNetwork and GraphValueNetwork
  - `graph_ppo_agent.py` - PPO agent using graph networks  
  - `graph_ppo_experience.py` - Experience buffer for graph data

### Database and Infrastructure
- **[Database Schema](infrastructure/database_schema.md)** - Complete PostgreSQL 9-table schema
- **[Technical Architecture](infrastructure/technical_architecture.md)** - Service architecture and Docker containers
- **[Neo4j Integration](infrastructure/neo4j_integration.md)** - Individual agent graph databases
- **[Resource Allocation](infrastructure/resource_allocation.md)** - Container resources and configuration
- **[Population Distribution](infrastructure/population_distribution.md)** - Agent placement and host selection

### Agent and Lifecycle Management
- **[Agent Loop](agent/agent_loop.md)** - Graph-PPO agent execution cycle
- **[Agent Host](scope/agent_host.md)** - Container hosting multiple agents
- **[Agent Process](agent/agent_process.md)** - Process management and lifecycle
- **[Agent Communication](agent/agent_communication.md)** - Inter-agent communication protocols
- **[Agent Seeding](agent/agent_seeding.md)** - Initial agent population setup
- **[Agent Naming and Identity](agent/agent_naming_and_identity.md)** - Claude API-generated names and MUD character creation
- **[MUD News Network](agent/mud_news_network.md)** - Claude API analysis of agent behaviors
- **[Agent Death and Restart](lifecycle/agent_death_and_restart.md)** - Automatic restart logic and health monitoring

### MUD Integration and Processing
- **[MUD Text Parsing Strategy](mud/mud_text_parsing_strategy.md)** - Comprehensive logging with unified pattern matching
- **[ROM Integration](mud/rom_integration.md)** - ROM 2.4b6 MUD platform integration
- **[Command Translation](mud/command_translation.md)** - JSON action DSL to MUD command mapping

### Semantic Processing
- **[Semantic Interface](semantics/semantic_interface.md)** - MUD text ↔ Graph-PPO processing
- **[Semantic Predicates](semantics/semantic_predicates.md)** - Structured event representation
- **[Semantic Tree](semantics/semantic_tree.md)** - Entity categorization hierarchy

### Testing and Scaling
- **[Black Box Testing Framework](testing/black_box_testing_framework.md)** - MUD-only observability testing approach
- **[MVP and Scaling Strategy](scaling/mvp_and_scaling_strategy.md)** - 2-3 agent validation and scaling plans
- **[MVP Scope](scope/mvp_scope.md)** - Minimum viable product definition

### Management and Scope
- **[MUD Manager](scope/mud_manager.md)** - Agent creation and database management
- **[Functional Architecture](scope/functional_architecture.md)** - System overview and agent lifecycle

## Future Ideas (Not Current Implementation)
- **[Genetic Evolution](ideas/genetic_evolution.md)** - Agent reproduction and crossover
- **[Self-Modifying Code Trees](ideas/self_modifying_code_trees.md)** - Agent programming capabilities

## Architecture Summary

**Graph-PPO agents** use **DGL graph neural networks** to process **semantic MUD events**, store persistent knowledge in **individual Neo4j databases per agent**, and generate **JSON action DSL output** while competing for survival in a **ROM 2.4b6 MUD world**.

### Key Implementation Decisions
- **Individual Neo4j databases** per agent for personalized world knowledge
- **Comprehensive MUD message logging** with unified pattern matching in PostgreSQL
- **Agent-controlled training frequency** with resource consequences
- **Claude API integration** for agent naming and MUD News Network
- **Docker health monitoring** with automatic container restart
- **2-3 agent minimum** for MVP validation of multi-agent interactions
