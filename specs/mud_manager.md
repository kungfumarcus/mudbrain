# MUD Manager

## Purpose

mud-manager is a single FastAPI service with three responsibilities: LLM broker, agent lifecycle management, and news generation.

## LLM Broker

A WebSocket server. Agent-hosts connect on startup and hold that connection open for their lifetime. The broker translates agent requests into LLM API calls and returns the responses.

### Backend

The broker uses **LiteLLM** internally. LiteLLM provides a unified interface over the OpenAI Chat Completions format and handles translation to provider-specific APIs. The active model is set by a single config value (e.g. `claude-haiku-4-5-20251001`). Switching providers or models is a configuration change only — no code changes required.

Current default: `claude-haiku-4-5-20251001` via Anthropic API.

Local LLM inference (e.g. Ollama) is not used currently but can be added later by changing the model string (e.g. `ollama/qwen2.5:3b`) and pointing LiteLLM at a local Ollama instance. The broker code is identical either way.

### Protocol

```
Agent connects → broker registers the connection
Agent sends request → broker calls LiteLLM → LLM API responds
Broker returns response to originating agent connection
Agent immediately sends next request → cycle continues
```

Agents are the only side that initiates requests. The broker never reaches out to agents.

### Request format (agent → broker)

```json
{
  "system_prompt": "...",
  "user_content": "## Current situation\n...\n\n## MUD output\n..."
}
```

`user_content` is a pre-assembled string built by agent-host. The broker passes it directly to the LLM — it has no knowledge of `immediate`, `general`, or `mud_buffer` as separate concepts.

### Response format (broker → agent)

```json
{
  "actions": ["flee", "quaff potion"],
  "immediate": "Took damage. Orc too strong. Retreating north.",
  "general": "Orcs in this area are stronger than expected. Potions help.",
  "usage": { "input_tokens": 412, "output_tokens": 38, "model_used": "claude-haiku-4-5-20251001" },
  "error": null
}
```

### Scheduling

With the Claude API backend, all LLM calls are concurrent async calls — agent requests and manager requests (name generation, news, context combination) run in parallel with no internal queue. Claude's infrastructure handles concurrency.

Manager code calls `litellm.acompletion()` directly and never goes through the WebSocket broker. The broker is only for agent-host connections.

If a local inference backend (Ollama) is added in future, a priority queue will be needed — agent requests first, manager requests when idle — since local inference is single-threaded per instance.

### News generation

mud-manager submits news generation requests via direct LiteLLM calls on a timer, independently of the broker.

## Agent Lifecycle Management

### Spawning

When a new agent is needed, `character_maker.py` (a mud-manager utility) creates the agent record:

1. Call LLM (`call_once`) to generate a unique character name. Check against existing `agents.character_name` values and retry if taken.
2. Assign character class (weighted for population balance; fixed for the agent's lifetime)
3. Generate a secure password
4. Assemble system prompt from template + character identity
5. Write agent record to postgres with `status = 'active'`

**MUD character creation is lazy.** mud-manager does not touch the MUD. The first time an agent-host logs in with the agent's credentials, agent-host drives the creation menus itself. Subsequent logins skip creation entirely.

### Death handling

When `POST /death/{character_id}` is called by agent-host:

1. Mark the `characters` row `status = 'dead'`, record cause, set `ended_at`
2. `immediate` is **not** cleared — the agent needs it to navigate back and retrieve its corpse on respawn

The agent-host container exits after reporting death. Docker restart policy triggers a new container, which calls `/assign` and begins a fresh session.

### Population management

mud-manager maintains a target agent population. If active agents fall below target, new agents are spawned to compensate.

### Fitness and culling

Agents are scored by `XP gained / time alive` across all their completed characters rows. Dying frequently reduces this score because dead time counts against the denominator.

Bottom performers (configurable %, default 20%) are culled:
1. Issue a `freeze <character_name>` command to the MUD (via a privileged telnet connection) to prevent the character logging in again
2. Set `agents.status = 'culled'` in postgres
3. Close the current `characters` row with `status = 'culled'`

Culled slots are filled with new agents. Top performers' `general` context may seed new agents — see [mvp_scope.md](mvp_scope.md).

## News Generation

Periodically, mud-manager reads recent `session_log` entries from postgres and submits a summary to the LLM broker with a prompt to generate a narrative. The result is stored in the `news` table. Observational only — does not affect agent behaviour.

Runs infrequently during MVP (e.g. once per hour).

## Dependencies

| Package | Purpose |
|---|---|
| `fastapi` + `uvicorn[standard]` | WebSocket broker server + health endpoint |
| `asyncpg` | Async PostgreSQL client |
| `litellm` | Unified LLM interface — translates broker requests to provider API calls; switching models or providers is a config change only |
