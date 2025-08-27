# Technical Architecture Specification

## Technology Stack
- **Language**: Python 3.11+
- **AI Library**: Graph-PPO (DGL + PyTorch)
- **MUD Platform**: ROM 2.4b6
- **Databases**: PostgreSQL 15 (Agent Data) + Neo4j (Graph Data) + MUD Database (Game State)
- **Containerization**: Docker + Docker Compose
- **Web Framework**: FastAPI (for APIs)

## Service Architecture
```
                    ┌─────────────┐
                    │Graph Database│
                    │   (Neo4j)   │
                    │ Semantic    │
                    │ Graphs      │
                    └─────────────┘
                           │
                           ▼
┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│ MUD Manager │    │ Agent Host   │◄──►│ MUD Server  │
│             │    │ (multiple)   │    │ (ROM 2.4b6) │
│             │    │┌────────────┐│    │             │
│             │    ││Graph-PPO   ││    │             │
│             │    ││Agents...   ││    │             │
│             │    │└────────────┘│    │             │
└─────────────┘    └──────────────┘    └─────────────┘
       │                   │                   │
       ▼                   ▼                   ▼
┌─────────────────────────────┐        ┌─────────────┐
│   Agent Database            │        │ MUD Database│
│    (PostgreSQL)             │        │ (Game State)│
│ Accounts, PPO Models,       │        │             │
│ Training Data               │        │             │
└─────────────────────────────┘        └─────────────┘
```

## Docker Composition
- **mud-server**: ROM MUD with its own database backend
- **mud-manager**: Agent lifecycle and workload management
- **agent-host**: AI agent execution with Graph-PPO engine (multiple replicas)
- **mud-news-network**: LLM analysis of agent behaviors and narrative generation
- **agent-database**: Agent data and PPO models (PostgreSQL)
- **graph-database**: Semantic graphs and relationships (Neo4j)
- **mud-database**: MUD game state and player data (separate from agent DBs)

## Network Architecture
- Internal Docker network for service communication
- MUD Server exposed on port 4000 (telnet)
- Database exposed for development access

## Resource Management
- Docker resource limits per service
- Multiple agents per host container
- Fair CPU and memory allocation per agent
- Resource isolation to ensure fair competition
