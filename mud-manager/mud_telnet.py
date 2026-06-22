"""Shared telnet wrapper for MUD connections.

Handles IAC negotiation via telnetlib3 and provides uniform
wait_for / read_for / drain / send primitives used by both
mud-manager (observer) and agent-host (agent loop).
"""

import asyncio
from typing import Callable

import telnetlib3


class MudTelnet:
    def __init__(
        self,
        on_send: Callable[[str], None] | None = None,
        on_receive: Callable[[str], None] | None = None,
    ) -> None:
        self._reader = None
        self._writer = None
        self._on_send = on_send
        self._on_receive = on_receive

    @property
    def connected(self) -> bool:
        return self._writer is not None

    async def connect(self, host: str, port: int) -> None:
        self._reader, self._writer = await telnetlib3.open_connection(host, port)

    def send(self, text: str) -> None:
        if self._on_send:
            self._on_send(text)
        self._writer.write(text)

    def close(self) -> None:
        if self._writer:
            self._writer.close()
        self._reader = None
        self._writer = None

    async def wait_for(self, pattern: str, timeout: float = 30) -> str:
        buf = ""
        deadline = asyncio.get_event_loop().time() + timeout
        while pattern.lower() not in buf.lower():
            remaining = deadline - asyncio.get_event_loop().time()
            if remaining <= 0:
                raise TimeoutError(f"Timed out waiting for {pattern!r}")
            try:
                chunk = await asyncio.wait_for(
                    self._reader.read(4096), timeout=min(remaining, 1.0)
                )
                if chunk:
                    if self._on_receive:
                        self._on_receive(chunk)
                    buf += chunk
            except asyncio.TimeoutError:
                continue
        return buf

    async def wait_for_any(self, patterns: list[str], timeout: float = 30) -> str:
        buf = ""
        deadline = asyncio.get_event_loop().time() + timeout
        while not any(p.lower() in buf.lower() for p in patterns):
            remaining = deadline - asyncio.get_event_loop().time()
            if remaining <= 0:
                raise TimeoutError(f"Timed out waiting for any of {patterns}")
            try:
                chunk = await asyncio.wait_for(
                    self._reader.read(4096), timeout=min(remaining, 1.0)
                )
                if chunk:
                    if self._on_receive:
                        self._on_receive(chunk)
                    buf += chunk
            except asyncio.TimeoutError:
                continue
        return buf

    async def read_for(self, seconds: float) -> str:
        buf = ""
        while True:
            try:
                chunk = await asyncio.wait_for(
                    self._reader.read(4096), timeout=seconds
                )
                if chunk:
                    if self._on_receive:
                        self._on_receive(chunk)
                    buf += chunk
            except asyncio.TimeoutError:
                break
        return buf

    async def drain(self) -> None:
        while True:
            try:
                await asyncio.wait_for(self._reader.read(4096), timeout=0.1)
            except asyncio.TimeoutError:
                break
