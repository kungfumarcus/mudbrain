"""Agent loop: assignment, MUD connection, login, LLM cycle, death handling."""

import asyncio
import json
import re
import sys
import textwrap
import time
from datetime import datetime, timezone

import asyncpg
import httpx

from settings import settings
from mud_telnet import MudTelnet

_BLOCKED_COMMANDS = frozenset({"quit", "delete", "shutdown", "reboot", "copyover"})

_BLOCK_WIDTH = 80


def _print_block(label: str, text: str) -> None:
    lines = ["", f"┌─ {label} " + "─" * (_BLOCK_WIDTH - len(label) - 4)]
    for para in text.split("\n"):
        for line in (textwrap.wrap(para, width=_BLOCK_WIDTH - 2) or [""]):
            lines.append(f"| {line}")
    lines.append("└" + "─" * (_BLOCK_WIDTH - 1))
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()
_DEATH_PATTERNS = ["You have been KILLED!!", "You are dead!"]

_GENERAL_FLUSH_EVERY = 10


class _TokenBalance:
    """Token bucket throttle — no banking cap, no pre-estimation.

    Accrues tokens at budget_per_second continuously.  Before each LLM call,
    wait until balance >= 0.  After the call, deduct actual tokens used.
    The balance can go negative; the next call pays off the deficit.

    Starting at 0 means the first call is always immediate.
    """

    def __init__(self, budget_per_second: float) -> None:
        self._rate = budget_per_second
        self._balance: float = 0.0
        self._last: float = time.monotonic()

    def _accrue(self) -> None:
        now = time.monotonic()
        self._balance += (now - self._last) * self._rate
        self._last = now

    async def wait(self) -> float:
        """Wait until balance >= 0.  Returns seconds actually slept."""
        self._accrue()
        if self._balance >= 0:
            return 0.0
        wait_secs = -self._balance / self._rate
        await asyncio.sleep(wait_secs)
        self._accrue()
        return wait_secs

    def consume(self, tokens: int) -> None:
        self._accrue()
        self._balance -= tokens


def _cost_weighted_tokens(usage: dict, output_weight: float) -> int:
    """Convert raw token counts to throttle cost using pricing ratios.

    Cache reads are cheap (0.1×), cache writes are slightly above input (1.25×),
    output tokens are the expensive ones (default 5× for Haiku).
    """
    return int(
        (usage.get("input_tokens") or 0) * 1.0
        + (usage.get("output_tokens") or 0) * output_weight
        + (usage.get("cache_read_tokens") or 0) * 0.1
        + (usage.get("cache_write_tokens") or 0) * 1.25
    )


# Class selection letters for this CircleMUD fork ([C]leric [T]hief [W]arrior [M]agic-user)
_CLASS_MAP = {
    "magic user": "M", "mage": "M", "wizard": "M",
    "cleric": "C", "priest": "C",
    "thief": "T", "rogue": "T",
    "warrior": "W", "fighter": "W",
}


class AgentLoop:
    def __init__(
        self,
        manager_url: str,
        mud_host: str,
        mud_port: int,
        db_url: str,
    ):
        self.manager_url = manager_url
        self.mud_host = mud_host
        self.mud_port = mud_port
        self.db_url = db_url
        self.state = "idle"

        self.agent_id: str | None = None
        self.character_id: str | None = None
        self.character_name: str | None = None
        self.character_class: str | None = None
        self.password: str | None = None
        self.system_prompt: str = ""
        self.general: str = ""
        self.immediate: str = ""

        def _on_send(t: str) -> None:
            sys.stdout.write(f"\n>>> {t.rstrip(chr(13)+chr(10))}\n")
            sys.stdout.flush()

        def _on_receive(t: str) -> None:
            sys.stdout.write(t)
            sys.stdout.flush()

        self._mud: MudTelnet = MudTelnet(on_send=_on_send, on_receive=_on_receive)
        self._http: httpx.AsyncClient | None = None
        self._pool: asyncpg.Pool | None = None
        self._throttle = _TokenBalance(settings.agent_token_budget_per_second)
        self._system_message: str | None = None
        self._mud_buffer: str = ""
        self._last_commands: list[str] = []
        self._cycle: int = 0

    async def run(self) -> None:
        self.state = "starting"
        self._pool = await asyncpg.create_pool(self.db_url)
        self._http = httpx.AsyncClient(base_url=self.manager_url, timeout=60)
        try:
            await self._assign()
            await self._connect_mud()
            await self._login()
            self.state = "running"
            await self._run_loop()
        finally:
            self.state = "stopped"
            self._mud.close()
            await self._http.aclose()
            await self._pool.close()

    # -------------------------------------------------------------------------
    # Setup
    # -------------------------------------------------------------------------

    async def _assign(self) -> None:
        for attempt in range(10):
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.post(f"{self.manager_url}/assign", timeout=30)
                    resp.raise_for_status()
                    data = resp.json()
                break
            except Exception as e:
                if attempt == 9:
                    raise
                print(f"[assign] attempt {attempt + 1} failed: {e} — retrying in 5s")
                await asyncio.sleep(5)
        self.agent_id = data["agent_id"]
        self.character_id = data["character_id"]
        self.character_name = data["character_name"]
        self.character_class = data.get("character_class", "warrior")
        self.password = data["password"]
        self.system_prompt = data["system_prompt"]
        self.general = data.get("general", "")
        self.immediate = ""

    async def _connect_mud(self) -> None:
        await self._mud.connect(self.mud_host, self.mud_port)
        print(f"MUD connected: {self.mud_host}:{self.mud_port}")

    async def _login(self) -> None:
        await self._wait_for("by what name", timeout=15)
        self._mud_send(self.character_name + "\r\n")
        await self._log_session("agent", self.character_name)

        prompt = await self._wait_for_any(
            ["password", "did i get that right"],
            timeout=15,
        )

        is_new = "did i get that right" in prompt.lower()
        if is_new:
            await self._create_character()
        else:
            self._mud_send(self.password + "\r\n")
            motd = await self._wait_for_any(["press return", "make your choice", ">"], timeout=30)
            if "press return" in motd.lower():
                self._mud_send("\r\n")

        mid = await self._wait_for_any(["make your choice", ">"], timeout=30)
        if "make your choice" in mid.lower():
            self._mud_send("1\r\n")
            initial = await self._read_mud(settle=2.0)
        else:
            initial = mid

        if is_new:
            self._mud_send("autoexit\r\n")
            initial += await self._read_mud(settle=1.0)

        self._mud_send("look\r\n")
        initial += await self._read_mud(settle=1.5)

        self._mud_buffer = initial
        await self._log_session("mud", initial)
        print(f"[{self.agent_id}] in world")

    async def _create_character(self) -> None:
        """Drive the CircleMUD new-character creation menus."""
        self._mud_send("Y\r\n")

        await self._wait_for("give me a password", timeout=10)
        self._mud_send(self.password + "\r\n")

        await self._wait_for("retype", timeout=10)
        self._mud_send(self.password + "\r\n")

        await self._wait_for("your sex", timeout=10)
        self._mud_send("M\r\n")

        await self._wait_for("select a class", timeout=10)
        class_num = _CLASS_MAP.get((self.character_class or "warrior").lower(), "4")
        self._mud_send(class_num + "\r\n")

        await self._wait_for("press return", timeout=20)
        self._mud_send("\r\n")

    # -------------------------------------------------------------------------
    # Main loop
    # -------------------------------------------------------------------------

    async def _run_loop(self) -> None:
        while True:
            if await self._ingest_mud(await self._read_mud(settle=2.0)):
                await self._reenter_after_death()
                continue

            # Wait for token budget; if we slept, drain output that arrived during the wait
            # so the LLM sees the freshest possible MUD state.
            if await self._throttle.wait() > 0:
                if await self._ingest_mud(await self._read_mud(settle=0.5)):
                    await self._reenter_after_death()
                    continue

            requested_at = datetime.now(timezone.utc)
            r = await self._http.post("/llm", json={
                "agent_id": self.agent_id,
                "system_prompt": self.system_prompt,
                "general": self.general,
                "user_content": self._build_user_content(),
            })
            r.raise_for_status()
            responded_at = datetime.now(timezone.utc)

            response = r.json()
            self._throttle.consume(
                _cost_weighted_tokens(response.get("usage") or {}, settings.output_token_weight)
            )

            self._system_message = response.get("error") or None
            if not self._system_message:
                new_immediate = response.get("immediate", "")
                new_general = response.get("general", "")
                if new_immediate:
                    self.immediate = new_immediate
                    _print_block("immediate", self.immediate)
                if new_general:
                    self.general = new_general
                    _print_block("general", self.general)
                sent = []
                for cmd in (response.get("actions") or []):
                    if _is_safe(cmd):
                        self._mud_send(cmd + "\r\n")
                        await self._log_session("agent", cmd)
                        sent.append(cmd)
                self._last_commands = sent

            self._cycle += 1
            await self._persist_context(flush_general=(self._cycle % _GENERAL_FLUSH_EVERY == 0))
            await self._log_interaction(response, requested_at, responded_at)
            self._mud_buffer = ""

    async def _ingest_mud(self, text: str) -> bool:
        """Log mud output and detect death. Returns True if agent died."""
        if not text:
            return False
        await self._log_session("mud", text)
        self._mud_buffer += text
        if _is_dead(text):
            return True
        return False

    # -------------------------------------------------------------------------
    # MUD I/O
    # -------------------------------------------------------------------------

    def _mud_send(self, text: str) -> None:
        self._mud.send(text)

    async def _wait_for(self, pattern: str, timeout: float = 30) -> str:
        return await self._mud.wait_for(pattern, timeout)

    async def _wait_for_any(self, patterns: list[str], timeout: float = 30) -> str:
        return await self._mud.wait_for_any(patterns, timeout)

    async def _read_mud(self, settle: float = 2.0) -> str:
        return await self._mud.read_for(settle)

    # -------------------------------------------------------------------------
    # DB writes
    # -------------------------------------------------------------------------

    async def _log_session(self, direction: str, text: str) -> None:
        async with self._pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO session_log (character_id, direction, raw_text) VALUES ($1, $2, $3)",
                self.character_id, direction, text,
            )

    async def _persist_context(self, flush_general: bool = False) -> None:
        if flush_general:
            async with self._pool.acquire() as conn:
                await conn.execute(
                    "UPDATE agents SET general = $1 WHERE id = $2",
                    self.general, self.agent_id,
                )

    async def _log_interaction(
        self,
        response: dict,
        requested_at: datetime,
        responded_at: datetime,
    ) -> None:
        usage = response.get("usage") or {}
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO llm_interactions (
                    character_id, requested_at, responded_at,
                    mud_buffer, last_commands, response_raw,
                    actions, immediate_written, general_written,
                    input_tokens, output_tokens,
                    cache_read_tokens, cache_write_tokens,
                    model_used, error
                ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)
                """,
                self.character_id,
                requested_at,
                responded_at,
                self._mud_buffer,
                json.dumps(self._last_commands),
                json.dumps(response),
                json.dumps(response.get("actions")),
                response.get("immediate"),
                response.get("general"),
                usage.get("input_tokens"),
                usage.get("output_tokens"),
                usage.get("cache_read_tokens"),
                usage.get("cache_write_tokens"),
                usage.get("model_used"),
                response.get("error"),
            )
            await conn.execute(
                "UPDATE agents SET tokens_used = tokens_used + $1 WHERE id = $2",
                _cost_weighted_tokens(usage, settings.output_token_weight),
                self.agent_id,
            )

    # -------------------------------------------------------------------------
    # Death
    # -------------------------------------------------------------------------

    async def _reenter_after_death(self) -> None:
        self.state = "dead"
        async with httpx.AsyncClient() as client:
            await client.post(
                f"{self.manager_url}/death/{self.character_id}",
                json={"cause": _classify_death(self._mud_buffer)},
                timeout=10,
            )
        motd = await self._wait_for_any(["press return", "make your choice"], timeout=30)
        if "press return" in motd.lower():
            self._mud_send("\r\n")
            await self._wait_for("make your choice", timeout=30)
        self._mud_send("1\r\n")
        self._mud_send("\r\n")
        initial = await self._read_mud(settle=2.0)
        self._mud_send("look\r\n")
        initial += await self._read_mud(settle=1.5)
        self._mud_buffer = initial
        await self._log_session("mud", initial)
        self.state = "running"
        print(f"[{self.agent_id}] back in world after death", flush=True)

    # -------------------------------------------------------------------------
    # Content assembly
    # -------------------------------------------------------------------------

    def _build_user_content(self) -> str:
        # general is passed as a separate cached block in the /llm request
        parts = []
        if self._system_message:
            parts.append(f"## system_message\n{self._system_message}")
        if self.immediate:
            parts.append(f"## immediate\n{self.immediate}")
        if self._mud_buffer:
            parts.append(f"## mud\n{self._mud_buffer}")
        if self._last_commands:
            parts.append(f"## commands\n{json.dumps(self._last_commands)}")
        return "\n\n".join(parts) if parts else "(no input)"


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------

def _is_safe(cmd: str) -> bool:
    first = cmd.strip().lower().split()
    return bool(first) and first[0] not in _BLOCKED_COMMANDS


def _is_dead(text: str) -> bool:
    lower = text.lower()
    return any(p.lower() in lower for p in _DEATH_PATTERNS)


def _classify_death(text: str) -> str:
    lower = text.lower()
    if "killed" in lower or "slain" in lower:
        return "combat"
    if "drown" in lower:
        return "drowning"
    if "poison" in lower:
        return "poison"
    if "starv" in lower or "hunger" in lower:
        return "starvation"
    if "fall" in lower:
        return "falling"
    return "unknown"
