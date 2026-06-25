# MudBrain

LLM-driven players learning to survive in a CircleMUD world.

## Overview

Each player is driven by an LLM (Claude via LiteLLM) that reads MUD output and issues commands. Memory is split into **immediate** (current plan) and **general** (durable knowledge), both persisted in PostgreSQL.

One **agent-host** container runs one player until it performs well enough to scale up.

## Architecture

```
CircleMUD Server (port 4000)
    ↕ telnet
agent-host (one player per container)
    ↕ HTTP /assign, /llm, /death
mud-manager (lifecycle + LLM broker + dashboard)
    ↕
PostgreSQL
```

## Stack

- **MUD**: CircleMUD 3.1 (Khorlane fork), world in `mud-server/world/`
- **LLM**: Claude API via LiteLLM (`LLM_MODEL` in compose)
- **Services**: Python / FastAPI
- **Database**: PostgreSQL 15
- **Orchestration**: Docker Compose

## Quick start

```bash
docker compose down -v   # reset DB/MUD volumes when schema changes
docker compose up --build
```

Dashboard: http://localhost:8000/dashboard  
Manual telnet: `play.bat` or telnet localhost 4000

## Local development

See [docs/dev.md](docs/dev.md) for running pytest without Docker.

World file edits under `mud-server/world/` are volume-mounted — restart the mud-server container to pick them up (no image rebuild). C patches in `mud-server/src_patch/` still require rebuild.

## Specifications

See [specs/](specs/) for historical reference (some details are stale).
