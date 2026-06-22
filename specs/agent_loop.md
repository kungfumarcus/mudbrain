# Agent Loop

## Overview

Each agent runs a continuous cycle: fire queued actions to the MUD, request a new plan from the LLM broker, receive a new action queue and updated context, repeat.

Action execution and LLM planning are sequential — the agent fires all actions, then immediately requests broker access, then waits for a response before acting again.

## Cycle

```
1. Fire all actions in action_queue to MUD (all at once)
   save action_queue as last_commands
2. MUD processes them at its own tick rate
3. Agent accumulates MUD output into mud_buffer
4. Request LLM access from broker (WebSocket)
5. When broker grants access:
     send: system_prompt + llm_context + mud_buffer + last_commands
     receive: new action_queue + new llm_context
6. Clear mud_buffer
7. Go to 1
```

On first run (no prior context), `llm_context` is empty and `last_commands` is empty. The agent begins at the MUD login prompt.

## LLM Request Payload

```
system_prompt       Static. Describes the agent's identity, available MUD commands,
                    and required output format. Injected at agent spawn with
                    character-specific fields (name, class, race).

llm_context         Written by the LLM on the previous turn. Free text. The LLM
                    uses this to carry forward anything it considers important —
                    strategy, observations, learned patterns. Bounded by a
                    configured max token length.

mud_buffer          All MUD output received since the last LLM response, ANSI
                    codes stripped. As the MUD processes each queued command it echoes
                    it back in the output stream, so the LLM can read through the
                    buffer and see exactly which of last_commands have executed and
                    what their results were. Commands not yet echoed are still pending.

last_commands       The full list of commands fired to the MUD in the previous cycle.
                    Used as a reference alongside mud_buffer — the LLM cross-checks
                    which commands have appeared in the buffer (executed) and which
                    have not (still pending or not yet processed).
```

## LLM Response Format

```json
{
  "actions": ["go north", "kill orc", "get sword"],
  "immediate": "Plan: explore north dungeon room by room. Flee if outnumbered. HP good.",
  "general": "Orcs attack on sight. North dungeon has better loot. Potions near fountain. Trolls too strong solo."
}
```

`actions` — array of raw MUD command strings. May be empty if the LLM wants to observe more MUD output before committing to a plan.

`immediate` — the agent's current situation, plan, and short-term intent. Replaces the previous value each turn. **Preserved across death** — the agent retains its last known situation so it can navigate back and retrieve its corpse.

`general` — accumulated world knowledge and tactical patterns. Replaces the previous value each turn. Persists across deaths and is transferable to new agents.

## System Prompt

The system prompt is static per agent lifetime. It contains:

- Agent identity: character name, class, race
- Description of the game world and the agent's goal (survive, gain XP, explore)
- List of valid MUD commands
- Required JSON output format
- Guidance that `context` is the agent's own memory and should be kept concise

The system prompt is assembled by mud-manager at agent spawn time and stored in postgres alongside the agent record.

## Context Management

Both `immediate` and `general` are bounded by configured max token lengths. If either exceeds its limit, it is truncated from the start. The LLM is instructed in the system prompt to keep both concise.

Both fields are persisted to postgres after every LLM response.

On death: both `immediate` and `general` are reloaded on respawn. `immediate` is preserved so the agent can navigate back to its corpse. `general` persists world knowledge across deaths.

On new agent creation seeded from a top performer: the new agent receives the source agent's `general` context. Its `immediate` starts empty.

## MUD Tick Speed

Combat round length is set via the `PULSE_VIOLENCE_SECS` build arg in `mud-server/Dockerfile` (default 6s). Increase it if LLM response times are too slow; decrease it once the system is running well.

## Error Handling

If the LLM returns malformed JSON, the agent logs the failure, leaves the action_queue empty, and immediately requests a new response. The mud_buffer continues to accumulate.

Dangerous MUD commands (`quit`, `delete`) are blocked by the agent-host before being sent to the MUD, regardless of LLM output.
