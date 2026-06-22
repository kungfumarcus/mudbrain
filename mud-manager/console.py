"""Console logging: formats and prints agent activity lines to stdout."""

from datetime import datetime

import observer


async def log(character_name: str, character_class: str, event: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    cls = (character_class or "?").capitalize()
    if event == "created":
        print(f"{ts} {character_name} ({cls}) {event}", flush=True)
    else:
        try:
            hp, xp = await observer.stat(character_name)
            stats = f" {hp}HP {xp}XP" if (hp or xp) else ""
        except Exception:
            stats = ""
        print(f"{ts} {character_name} ({cls}{stats}) {event}", flush=True)
