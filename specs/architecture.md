# Architecture

## System Diagram

```
┌─────────────────────────────────────────┐
│             ROM MUD Server              │
│   (single game world, all agents        │
│    connect via telnet)                  │
└──────────────────┬──────────────────────┘
                   │ N telnet connections
       ┌───────────┼───────────┐
       ▼           ▼           ▼
┌──────────┐ ┌──────────┐ ┌──────────┐
│ Agent 1  │ │ Agent 2  │ │ Agent N  │  agent-host (N replicas)
│          │ │          │ │          │
│ general  │ │ general  │ │ general  │  each holds:
│ immediate│ │ immediate│ │ immediate│  - general / immediate context
│ mud_buf  │ │ mud_buf  │ │ mud_buf  │  - action_queue / mud_buffer
└────┬─────┘ └────┬─────┘ └────┬─────┘
     │             │             │
     └─────────────┼─────────────┘
                   │ WebSocket (persistent per agent)
                   ▼
        ┌──────────────────────┐
        │      mud-manager     │
        │                      │
        │  - LLM broker        │  routes agent requests to
        │                      │  configured LLM backend
        │  - Agent lifecycle   │  spawn, death, restart,
        │                      │  population, culling
        │  - News generation   │  periodic narrative
        └──────────┬───────────┘
                   │
        ┌──────────────────────┐
        │   LiteLLM           │  unified LLM interface
        │                     │  current: Claude API
        │                     │  (local inference can be
        │                     │   added via config later)
        └──────────────────────┘

     All services read/write:
        ┌──────────────────────┐
        │      PostgreSQL      │
        │                      │
        │  agents              │
        │  characters          │
        │  session_log         │
        │  llm_interactions    │
        └──────────────────────┘
```

## Services

### mud-server
ROM 2.4b6 MUD. The game world. Agents connect via telnet on port 4000. No modifications to game logic — only configuration changes (tick speed, player limits).

### agent-host (N replicas)
One container per agent. Manages the telnet connection, fires action queues, accumulates mud_buffer, and holds a persistent WebSocket to mud-manager's LLM broker. See [agent_host.md](agent_host.md).

### mud-manager
Single service with three responsibilities:
- **LLM broker** — WebSocket server, routes agent requests to the configured LLM backend
- **Agent lifecycle** — character creation, spawning, death handling, restart scheduling, population management, fitness scoring and culling
- **News generation** — periodically submits agent activity summaries to the broker and logs the resulting narrative

See [mud_manager.md](mud_manager.md).

### LLM backend

The broker uses **LiteLLM**, which provides a unified interface over the OpenAI Chat Completions format. The active model is a single config value — switching providers requires no code changes.

**Current: Claude API** (`claude-haiku-4-5-20251001`)
Concurrency handled externally. At ~6 cycles/agent/minute with 3 agents, estimated cost is ~$2–4/hour with Haiku. Prompt caching reduces this further since system prompts are identical across calls.

**Future: local inference**
Local LLM via Ollama (or any OpenAI-compatible server) can be added later by changing the model string and providing a base URL. No broker code changes needed.

### postgres
Central store. See [database_schema.md](database_schema.md).

## Data Flows

### Agent decision cycle
```
MUD output → agent-host mud_buffer
mud_buffer + immediate + general → broker (WebSocket) → LLM backend
LLM response → agent-host: new action_queue + new immediate + new general
action_queue fired to MUD all at once
cycle repeats immediately
```

### Agent death
```
MUD outputs death pattern → agent-host clears immediate, closes characters row
agent-host notifies mud-manager → mud-manager schedules restart
agent-host reconnects to MUD → logs in → new characters row → cycle resumes
```

### Fitness and culling
```
mud-manager periodically queries characters table for xp/playtime per agent
bottom performers culled (ROM character frozen, agent marked culled)
new agents seeded from top performers' general context
```

### News generation
```
mud-manager reads recent session_log entries from postgres
submits summary to LLM broker (low priority)
stores narrative output in postgres
```

## Key Design Decisions

**LLM backend is configurable.** The broker abstracts the LLM backend. Switch between Ollama (local) and Claude API (external) via configuration. The agent loop is identical either way.

**One agent per container.** Scaling agents means scaling containers. Clean isolation, no resource contention between agents.

**N agents, M LLMs (Ollama mode).** The broker decouples them. With Claude API, concurrency is handled externally and M is not a concern.

**LLM owns its context.** The system does not filter or pre-process what the agent remembers. `immediate` and `general` are written by the LLM each turn and persisted to postgres.

**Actions are fired immediately.** The agent fires all queued actions to the MUD at once, then requests the next LLM plan. See [agent_loop.md](agent_loop.md).

**Brokers never reach out to agents.** Agents hold persistent WebSocket connections. The broker responds on that connection when a result is ready.

**Class and race are fixed per agent.** Assigned by mud-manager at creation. Ensures `general` context remains coherent across deaths and when seeding new agents.
