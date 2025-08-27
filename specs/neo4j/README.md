# Neo4j Schema Overview

## Database Architecture

Each agent maintains its own isolated Neo4j database for semantic world knowledge and experience memory.

## Database Naming Convention
```
Database per agent: agent_{agent_id}
Example: agent_123abc -> database "agent_123abc"
```

## Schema Files

### Core Schemas
- **[agent_nodes.cypher](agent_nodes.cypher)** - Agent identity and metadata
- **[entity_nodes.cypher](entity_nodes.cypher)** - Game world entities (NPCs, items, etc.)
- **[location_nodes.cypher](location_nodes.cypher)** - Rooms, areas, and spatial memory
- **[event_nodes.cypher](event_nodes.cypher)** - Experiences, actions, and outcomes
- **[relationships.cypher](relationships.cypher)** - How entities connect and interact

### Data Flow
```
MUD Text → Semantic Events → Graph Nodes & Relationships → Agent Memory
```

## Key Design Principles

### 1. Agent Isolation
- Each agent has completely separate Neo4j database
- No cross-agent data sharing at graph level
- Enables personalized world knowledge per agent

### 2. Semantic Focus
- Store **meaning** not raw text (raw text stays in PostgreSQL)
- Graph represents **relationships** and **knowledge**
- Optimized for **reasoning** not logging

### 3. Temporal Memory
- Events have timestamps but aren't time-series data
- Focus on **semantic relationships** over chronological order
- Recent events may have higher weights for decision making

### 4. Pruning and Cleanup
- Agents can delete/modify their own semantic memory
- Less important relationships fade over time
- Memory management is agent-controlled

## PostgreSQL vs Neo4j Responsibilities

### PostgreSQL (System Operations)
- Raw MUD message logging (`mud_message`)
- Action audit trail (`agent_action`) 
- Pattern matching results (`mud_message_match`)
- PPO training checkpoints (`ppo_model_checkpoint`)
- System resource tracking (`agent_resource_usage`)

### Neo4j (Semantic Knowledge)
- Game world entities and their properties
- Spatial relationships between locations
- Experience memory and learned patterns
- Action reasoning and decision context
- Adaptive knowledge that agents can modify

This separation allows PostgreSQL to handle system operations and auditing while Neo4j focuses purely on the semantic graph reasoning that powers the agents' decision-making.
