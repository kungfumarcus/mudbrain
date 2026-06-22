# MUD Integration

## MUD Server

The game world runs as a standard telnet server on port 4000. Agents connect as normal players. Built from MUD 3.1 source with `PULSE_VIOLENCE_SECS` configurable at build time — set via `docker-compose.yml` build arg (default 6s, giving agents enough time to respond between combat rounds).

## Telnet Connection

Each agent-host maintains one persistent telnet connection per agent. The connection is established at container startup and held open for the agent's lifetime.

```
connect to mud-server:4000
handle login
enter agent loop
on death: close connection, notify mud-manager
on respawn: reconnect and log back in
```

ANSI escape codes are stripped from all incoming MUD text before it enters the mud_buffer.

## Character Creation

Character creation is **lazy** — it happens on first login, driven by agent-host. The LLM never sees creation prompts; its first mud_buffer is a room description.

### Who creates what

- **Agent record** (`agents` table): created by `character_maker.py`. It generates the name (via `call_once`), password, class, and system prompt, then writes the row with `status = 'active'`. Does not touch the MUD.
- **MUD character**: created by agent-host on first login. When the MUD responds "Did I get that right?", agent-host drives the full creation flow (confirm → password × 2 → sex → class → stat accept). Subsequent logins skip this entirely.

### Login after death/respawn

On respawn, the agent-host reconnects and logs in automatically. `general` and `immediate` are both reloaded from postgres. A new `characters` row is created.

## MUD Output Processing

### ANSI stripping

```python
ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
clean = ansi_escape.sub('', raw)
```

Applied to all incoming MUD text before it enters mud_buffer.

### Logging

Every line of MUD output (before ANSI stripping) is written to `session_log` with `direction = 'mud'`. Every command sent is written with `direction = 'agent'`. This is an append-only audit log used for debugging and news generation. It is never read back into the agent loop.

## Death Detection

The agent-host monitors mud_buffer for patterns indicating agent death:

```
"You have been slain"
"You are dead!"
"<name> is dead!!"
"You are mortally wounded"
```

On match:
1. Call `POST /death/{character_id}` on mud-manager (closes the characters row)
2. Close MUD telnet connection
3. Halt agent loop — Docker restarts the container, which triggers a new `/assign`

### Death cause classification

Death messages are matched against cause categories (combat, starvation, drowning, falling, poison, unknown) for logging purposes. Not exposed to the LLM.

## Command Sending

Commands are sent to the MUD as plain text over telnet, one per line:

```python
for command in action_queue:
    telnet.write(command.encode() + b"\r\n")
```

All commands are sent immediately at the start of each cycle. The MUD processes them at its own tick rate and echoes each back in the output stream as it executes.

### Blocked commands

The following are blocked before sending regardless of LLM output:

```
quit, delete, shutdown, reboot
```

Blocked commands are logged and dropped. The rest of the queue continues.

## Valid MUD Commands (reference for system prompt)

Standard MUD commands available to agents:

```
Movement:    north south east west up down ne nw se sw
Combat:      kill <target>  flee  consider <target>
Items:       get <item>  drop <item>  wear <item>  remove <item>
             wield <weapon>  hold <item>  give <item> <target>
Consumables: eat <item>  drink <container>  quaff <potion>
Information: look  look <target>  score  inventory  equipment
             skills  spells  who  time  weather
Social:      say <message>  tell <name> <message>  emote <action>
Magic:       cast '<spell>'  cast '<spell>' <target>
Misc:        buy <item>  sell <item>  list  rest  sleep  wake  stand
```

This list is included in every agent's system prompt.
