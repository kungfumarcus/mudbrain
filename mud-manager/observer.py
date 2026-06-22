"""Persistent immortal telnet connection for querying live player stats."""

import asyncio
import re

from mud_telnet import MudTelnet

_ANSI_RE = re.compile(r'\x1b\[[0-9;]*m')
_HP_RE = re.compile(r'Hit p\.\:\[(\d+)/')
_XP_RE = re.compile(r'XP: \[\s*(\d+)\]')

_conn: MudTelnet | None = None
_lock: asyncio.Lock | None = None


async def connect(host: str, port: int, password: str) -> None:
    global _conn, _lock
    _lock = asyncio.Lock()
    _conn = MudTelnet()

    for attempt in range(10):
        try:
            await _conn.connect(host, port)
            break
        except Exception:
            await asyncio.sleep(3)
    else:
        raise RuntimeError(f"Observer: could not connect to {host}:{port}")

    _conn.send(f"Observer\r\n{password}\r\n\r\n1\r\n")
    print(f"Observer connected to {host}:{port}", flush=True)


async def stat(character_name: str) -> tuple[int, int]:
    """Returns (current_hp, xp) for an online character. Returns (0, 0) if unavailable."""
    if _conn is None or not _conn.connected or _lock is None:
        return 0, 0
    async with _lock:
        await _conn.drain()
        _conn.send(f"stat {character_name}\r\n")
        output = await _conn.read_for(1.5)
    output = _ANSI_RE.sub('', output)
    hp = int(m.group(1)) if (m := _HP_RE.search(output)) else 0
    xp = int(m.group(1)) if (m := _XP_RE.search(output)) else 0
    return hp, xp
