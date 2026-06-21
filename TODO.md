# TODO

## mud-manager

- [ ] LiteLLM integration in broker (`/broker` WebSocket handler)
- [ ] Agent spawning: character creation via temporary telnet session
- [ ] Agent assignment: assign agent record to connecting agent-host
- [ ] Death handling: schedule restart on death notification
- [ ] Fitness scoring: query `characters` table, rank by XP/time
- [ ] Culling: freeze ROM character, mark agent culled in postgres
- [ ] News generation: periodic session_log query → LLM → news table

## agent-host

- [ ] Broker connection: WebSocket client to mud-manager, receive agent assignment
- [ ] MUD connection: telnetlib3 connect, handle login prompts automatically
- [ ] Agent loop: fire actions → accumulate mud_buffer → request LLM → parse response
- [ ] Session logging: write both directions to session_log table
- [ ] LLM interaction logging: write request/response to llm_interactions table
- [ ] XP tracking: parse "You receive X experience points" → update characters.xp_gained
- [ ] Death detection: pattern match → clear immediate → notify broker → close connection
- [ ] Command safety: block quit/delete/shutdown/reboot before sending

## infrastructure

- [ ] ROM MUD Docker image (rom:2.4b6) — build or source
- [ ] .env file with ANTHROPIC_API_KEY and POSTGRES_PASSWORD
