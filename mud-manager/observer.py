"""Persistent immortal telnet connection for querying live player stats."""

import asyncio
import re

from mudbrain_mud import MudClient, strip_ansi

_HP_RE = re.compile(r'Hit p\.\:\s*\[\s*(\d+)/')
_XP_RE = re.compile(r'XP:\s*\[\s*(\d+)\]')
_ROOM_RE = re.compile(r'In room:\s*(\d+)\s*\(([^)]+)\)')

_conn: MudClient | None = None
_lock: asyncio.Lock | None = None


async def connect(host: str, port: int, password: str) -> None:
    global _conn, _lock
    _lock = asyncio.Lock()
    _conn = MudClient()

    for attempt in range(10):
        try:
            await _conn.connect(host, port)
            break
        except Exception:
            await asyncio.sleep(3)
    else:
        raise RuntimeError(f"Observer: could not connect to {host}:{port}")

    await _conn.wait_for("by what name", timeout=15)
    _conn.send("Observer\r\n")

    prompt = await _conn.wait_for_any(["did i get that right", "password"], timeout=15)

    if "did i get that right" in prompt.lower():
        _conn.send("Y\r\n")
        await _conn.wait_for("give me a password", timeout=10)
        _conn.send(f"{password}\r\n")
        await _conn.wait_for("retype", timeout=10)
        _conn.send(f"{password}\r\n")
        await _conn.wait_for("your sex", timeout=10)
        _conn.send("M\r\n")
        await _conn.wait_for("select a class", timeout=10)
        _conn.send("W\r\n")
        await _conn.wait_for("press return", timeout=20)
        _conn.send("\r\n")
    else:
        _conn.send(f"{password}\r\n")
        motd = await _conn.wait_for_any(["press return", "make your choice", ">"], timeout=30)
        if "press return" in motd.lower():
            _conn.send("\r\n")
            motd = await _conn.wait_for_any(["make your choice", ">"], timeout=30)
        if "make your choice" in motd.lower():
            _conn.send("1\r\n")
    await _conn.read_for(2.0)
    _conn.send("invis\r\n")
    await _conn.read_for(1.0)

    print(f"Observer connected to {host}:{port}", flush=True)


async def stat(character_name: str) -> tuple[int, int, str | None]:
    """Returns (current_hp, xp, room_name) for an online character."""
    if _conn is None or not _conn.connected or _lock is None:
        return 0, 0, None
    async with _lock:
        await _conn.drain()
        _conn.send(f"stat {character_name}\r\n")
        output = await _conn.read_for(1.5)
    output = strip_ansi(output)
    hp = int(m.group(1)) if (m := _HP_RE.search(output)) else 0
    xp = int(m.group(1)) if (m := _XP_RE.search(output)) else 0
    room = m.group(2).strip() if (m := _ROOM_RE.search(output)) else None
    return hp, xp, room
