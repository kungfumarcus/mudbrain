"""Agent loop: telnet connection to MUD, WebSocket connection to broker."""

# See specs/agent_loop.md for the full cycle design.
# See specs/agent_host.md for state description.


class AgentLoop:
    def __init__(self, broker_url: str, mud_host: str, mud_port: int, db_url: str):
        self.broker_url = broker_url
        self.mud_host = mud_host
        self.mud_port = mud_port
        self.db_url = db_url
        self.state = "idle"

        # Agent identity (received from broker on connect)
        self.agent_id: str | None = None
        self.character_id: str | None = None
        self.system_prompt: str = ""
        self.general: str = ""
        self.immediate: str = ""

        # Runtime state
        self.action_queue: list[str] = []
        self.last_commands: list[str] = []
        self.mud_buffer: str = ""

    async def run(self) -> None:
        # TODO: connect to broker WebSocket, receive agent assignment
        # TODO: connect to MUD via telnetlib3 (see specs/mud_integration.md)
        # TODO: run the agent cycle (see specs/agent_loop.md):
        #   1. fire action_queue to MUD, save as last_commands
        #   2. accumulate MUD output into mud_buffer
        #   3. request LLM via broker
        #   4. parse response: new action_queue, immediate, general
        #   5. persist immediate + general to postgres
        #   6. clear mud_buffer, repeat
        self.state = "running"
        print(
            f"AgentLoop started — broker: {self.broker_url}, "
            f"MUD: {self.mud_host}:{self.mud_port}"
        )
