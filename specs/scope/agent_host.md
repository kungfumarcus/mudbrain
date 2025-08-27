# Agent Host Specification

## Purpose
Runs Graph-PPO agents with resource constraints, semantic processing, and MUD integration.

## Core Responsibilities
- Execute Graph-PPO agent decision loops
- Interface with MUD server (telnet connection)
- Process semantic events into DGL graphs
- Connect to individual Neo4j databases for persistent memory
- Enforce CPU/memory quotas per agent
- Handle agent crashes and restarts

## Key Components
- **Graph-PPO Engine**: DGL-based policy and value networks
- **Semantic Processor**: MUD text → semantic events → DGL graphs
- **Sentence Transformer**: Convert events to node feature embeddings
- **Neo4j Client**: Individual graph database per agent
- **MUD Interface**: Telnet client for game interaction
- **Resource Manager**: Docker limits enforcement
- **DSL Generator**: Human-readable output of agent decisions

## Agent Lifecycle
1. Load Graph-PPO model from PostgreSQL database
2. Initialize Neo4j graph database for agent
3. Connect to MUD server
4. Run observe→graph→decide→act loop every 250ms
5. Train Graph-PPO when agent chooses training meta-action
6. Store experiences in Neo4j for persistent memory
7. Save model state periodically

## Resource Limits
- Fair CPU and memory allocation per agent
- Multiple agents per host container (typically 5-10)
- Individual Neo4j databases per agent
- Isolated Graph-PPO models and experience buffers
- Resource isolation via Docker
}
```

## Configuration
- MUD server connection details
- Resource limits per agent (CPU %, memory MB)
- Maximum agents per host instance
- Database connection string
- DSL execution timeouts
- Memory persistence settings
