"""Shared MUD telnet client — ANSI stripped on all reads used for game logic."""

from typing import Callable

from mudbrain_mud.ansi import strip_ansi
from mudbrain_mud.telnet import MudTelnet


class MudClient:
    def __init__(
        self,
        on_send: Callable[[str], None] | None = None,
        on_receive: Callable[[str], None] | None = None,
    ) -> None:
        self._telnet = MudTelnet(on_send=on_send, on_receive=on_receive)

    @property
    def connected(self) -> bool:
        return self._telnet.connected

    async def connect(self, host: str, port: int) -> None:
        await self._telnet.connect(host, port)

    def send(self, text: str) -> None:
        self._telnet.send(text)

    def close(self) -> None:
        self._telnet.close()

    async def wait_for(self, pattern: str, timeout: float = 30) -> str:
        return strip_ansi(await self._telnet.wait_for(pattern, timeout))

    async def wait_for_any(self, patterns: list[str], timeout: float = 30) -> str:
        return strip_ansi(await self._telnet.wait_for_any(patterns, timeout))

    async def read_for(self, seconds: float) -> str:
        return strip_ansi(await self._telnet.read_for(seconds))

    async def drain(self) -> None:
        await self._telnet.drain()
