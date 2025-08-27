# MudBrain

**Graph-enhanced PPO agents learning to survive in a fantasy MUD world.**

## Project Overview

Graph-PPO agents learn to survive in a persistent ROM MUD world through:
- **Graph-based reasoning** about game world relationships and entities using DGL networks
- **Semantic understanding** via sentence transformers and graph neural networks
- **Persistent memory** of world knowledge stored in individual Neo4j databases per agent
- **Training-as-action** where agents autonomously decide when to improve themselves
- **Comprehensive logging** of all MUD interactions with pattern recognition and coverage analysis

## Key Features

- **Graph-PPO Intelligence** - PPO enhanced with DGL graph neural networks for relational reasoning
- **Individual Agent Databases** - Each agent maintains its own Neo4j graph database for persistent knowledge
- **Autonomous Training** - Agents choose when to train vs act, with resource consequences for their decisions
- **MUD News Network** - Claude API analyzes agent behaviors and creates engaging narratives
- **Comprehensive MUD Logging** - Every message logged with unified pattern matching and coverage tracking
- **PostgreSQL Schema** - 9-table database design covering agent lifecycle, training data, and message processing
- **Docker Health Monitoring** - Automatic container restart on failure with health check endpoints

## Architecture

- **Graph-PPO Core** - DGL graph networks replace standard PPO MLPs for relational reasoning
- **Individual Agent Memory** - Each agent has its own Neo4j database for personalized world knowledge
- **Comprehensive MUD Integration** - ROM 2.4b6 with complete message logging and pattern tracking
- **PostgreSQL Backend** - 9-table schema handling agent lifecycle, training sessions, and MUD message processing
- **Claude API Integration** - Agent naming, character generation, and MUD News Network analysis
- **Docker Architecture** - Health-monitored containers with automatic restart capabilities

## Technical Architecture

### Database Schema (PostgreSQL)
- **agent** - Agent lifecycle and metadata
- **mud_message** - Complete logging of all MUD text for debugging and analysis
- **agent_action** - Immutable audit log of every action taken by agents
- **mud_message_match** - Pattern matching results with graph JSON representations (crucial persistent data)
- **ppo_model_checkpoint** - Neural network state persistence and training history
- **agent_resource_usage** - CPU/memory tracking and resource management

### Semantic Knowledge (Neo4j per Agent)
- **Agent nodes** - Agent identity, strategy, and current state
- **Entity nodes** - NPCs, items, environmental objects with learned properties
- **Location nodes** - Rooms, areas, and spatial memory with safety assessments
- **Event nodes** - Actions, experiences, and learned patterns
- **Relationships** - How entities interact, connect, and influence each other

### Docker Containers
- **mud-server** - `rom:2.4b6` - ROM MUD with fantasy world
- **mud-manager** - `mudbrain-manager:latest` - FastAPI service managing database operations and agent lifecycle
- **agent-host** - `mudbrain-agent:latest` - FastAPI service running Graph-PPO agents (scales horizontally)
- **mud-news-network** - `mudbrain-news:latest` - FastAPI service with Claude API for narrative generation
- **neo4j** - `neo4j:latest` - Individual graph databases per agent for semantic world knowledge
- **postgres** - `postgres:15` - Unified backend for agent data, training history, and MUD message logging

### Core Components
- **Graph-PPO Networks** - DGL-based policy and value networks using GraphSAGE convolutions
- **Semantic Event Processing** - Sentence transformers convert MUD text to node features for graph construction
- **Individual Agent Memory** - Each agent maintains its own Neo4j database for personalized world knowledge
- **Action DSL Generation** - JSON-format semantic actions from {"move": ["north", "me"]} to complex nested structures
- **MUD News Network** - Claude API creates engaging stories from agent behavior patterns and interactions
- **Training Resource Management** - Agents decide when to train with configurable resource consequences
- **Comprehensive Message Logging** - Every MUD message tracked with pattern matching and coverage analysis
- **FastAPI Event-Driven Architecture** - Async services responding to database events and telnet connections

### Agent Flow
```
MUD Text → Semantic Events → Graph Construction → Graph-PPO → JSON Actions → MUD Commands
                    ↓                                     ↑
              PostgreSQL Audit Log              Individual Neo4j Graph
              (raw text, actions,              (semantic relationships,
               pattern matches)                learned knowledge)
```

### Data Separation Strategy
- **PostgreSQL** - System operations, audit trails, debugging data that never gets deleted
- **Neo4j** - Semantic knowledge and relationships that agents can modify and prune
- **Key insight** - Raw logs stay forever in PostgreSQL, but semantic memory in Neo4j is agent-controlled

### MVP Success Criteria
- **2-3 agents minimum** for validation of multi-agent interactions
- **Agent-controlled training** with measurable performance impact
- **Individual Neo4j databases** successfully storing and retrieving semantic knowledge
- **Comprehensive logging** with 95%+ pattern match coverage of MUD messages
- **Automatic restart** of failed agents with proper health monitoring
- **MUD News Network** generating engaging narratives from agent behaviors
- **FastAPI services** with clean async event handling and database connectivity
