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
  "agent_id": "uuid",
  "system_prompt": "...",
  "immediate": "...",
  "general": "...",
  "mud_buffer": "...",
  "last_commands": ["go north", "kill orc"]
}
```

### Response format (broker → agent)

```json
{
  "actions": ["flee", "quaff potion"],
  "immediate": "Took damage. Orc too strong. Retreating north.",
  "general": "Orcs in this area are stronger than expected. Potions help."
}
```

### News generation

mud-manager submits news generation requests through the broker on its own behalf, using the same LiteLLM call path as agent requests.

## Agent Lifecycle Management

### Spawning

When a new agent is needed (at startup or after culling):

1. Call LLM to generate a unique character name — a short, fantasy-appropriate prompt returning a single name. Check against existing `agents.character_name` values and retry if taken.
2. Assign character class and race (weighted for population balance; fixed for agent lifetime)
3. Generate a secure password
4. Assemble system prompt from template + character identity
5. Write agent record to postgres
6. Open a temporary telnet connection to ROM and drive character creation (name, password, class, race, gender, stat roll)
7. Disconnect temporary connection
8. Signal agent-host to connect and begin the agent loop

### Death handling

When notified of an agent death by agent-host:

1. Schedule restart after a delay (configurable per death cause)
2. Check for death loop (same cause, same location, repeated quickly) — if detected, extend delay or flag for review

### Population management

mud-manager maintains a target agent population. If active agents fall below target, new agents are spawned to compensate.

### Fitness and culling

Agents are scored by `XP gained / time alive` across all their completed characters rows. Dying frequently reduces this score because dead time counts against the denominator.

Bottom performers (configurable %, default 20%) are culled:
1. Issue a `freeze <character_name>` command to ROM (via a privileged telnet connection) to prevent the character logging in again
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
