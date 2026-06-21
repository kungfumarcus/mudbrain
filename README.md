# MudBrain

LLM-driven agents learning to survive in a ROM MUD world.

## Overview

Agents connect to a ROM 2.4b6 MUD via telnet and play autonomously. Each agent is driven by a local LLM (served via Ollama) that reads MUD output and issues commands. The LLM owns its own memory, split into immediate context (current plan and situation) and general context (accumulated world knowledge). General context persists across deaths and can be combined across agents to seed new ones.

## Architecture

```
ROM MUD Server
    ↕ telnet (N agents)
Agent Hosts (N containers, one per agent)
    ↕ WebSocket
mud-manager (LLM broker + lifecycle + news)
    ↕ HTTP
Ollama Pool (M LLM instances)
    ↕
PostgreSQL (all persistent state)
```

N agents and M LLM instances scale independently. The broker routes agent requests to idle Ollama instances.

## Key Design Decisions

- **LLM owns its context** — the system does not filter or pre-select what the agent remembers
- **One agent per container** — clean isolation, scale by adding containers
- **Actions fired immediately** — all queued commands sent to MUD at once; LLM plans next while MUD processes
- **Split context** — `immediate` (cleared on death) and `general` (persists, transferable)
- **No GPU required** — runs CPU-only on developer hardware; swap model when hardware improves

## Specifications

See [specs/](specs/) for full documentation.

## Stack

- **MUD**: ROM 2.4b6
- **LLM runtime**: Ollama (default model: Qwen 2.5 3B Q4)
- **Services**: Python / FastAPI
- **Database**: PostgreSQL 15
- **Orchestration**: Docker Compose
