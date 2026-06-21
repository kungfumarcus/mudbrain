# Archive

These documents describe approaches that were considered and superseded. They are kept for reference.

## What changed and why

The original design used Graph-PPO (reinforcement learning with DGL graph neural networks) as the agent decision-making engine, with Neo4j for per-agent semantic memory. This required solving several hard problems simultaneously: MUD text → graph construction, GNN architecture, PPO convergence, and semantic event extraction.

The current design replaces Graph-PPO with a local LLM (served via Ollama). The LLM owns its own context and memory. This removes the entire RL training pipeline and graph infrastructure.

## Contents

| File/Folder | What it described |
|---|---|
| `graph_ppo/` | DGL graph networks, PPO algorithm, experience buffers, SAGEConv layers |
| `neo4j/` | Per-agent Neo4j graph databases for semantic world knowledge |
| `semantics/` | MUD text → semantic events → DGL graph pipeline |
| `ideas/` | Genetic evolution, self-modifying code trees |
| `agent_communication.md` | PPO-based communication rewards and learning |
| `agent_seeding.md` | PPO random weight initialisation and genetic crossover |
| `mud_news_network.md` | Separate Claude API service for narrative generation (absorbed into mud-manager) |
| `neo4j_integration.md` | Neo4j connection and query patterns |
| `population_distribution.md` | Multi-agent-per-host distribution (superseded by one agent per container) |
| `resource_allocation.md` | PPO training resource limits and GNN hyperparameters |
| `command_translation.md` | Semantic DSL translation layer (LLM now outputs MUD commands directly) |
| `character_creation_patterns.md` | Pattern matching for character creation prompts |
| `black_box_testing_framework.md` | Testing framework referencing PPO internals |
