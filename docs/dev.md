# Development

## Prerequisites

- Podman with compose (`podman compose`)
- Python 3.11+ for local pytest
- `ANTHROPIC_API_KEY` in environment or `.env` for compose

## Scripts (run from repo root)

```powershell
.\scripts\build.ps1 -Target agent      # one service
.\scripts\build.ps1 -Target all        # mud + manager + agent (e.g. after lib/ change)
.\scripts\up.ps1                       # start / recreate all services
.\scripts\down.ps1                     # stop, keep volumes
.\scripts\reset.ps1                    # stop, wipe volumes, start (schema or MUD pfile reset)
.\scripts\restart-mud.ps1              # world file edits only (volume-mounted)
.\scripts\test.ps1                     # pytest both Python services
.\scripts\logs.ps1                     # all logs; or .\scripts\logs.ps1 mudbrain-agent-host
```

## What to rebuild

| Changed | Do |
|---------|-----|
| `agent-host/` | `build.ps1 -Target agent` then recreate agent service |
| `mud-manager/` | `build.ps1 -Target manager` then recreate manager service |
| `lib/mudbrain_mud/` | `build.ps1 -Target all` (embedded in both Python images) |
| `mud-server/src_patch/` or Dockerfile | `build.ps1 -Target mud` |
| `mud-server/world/` | `restart-mud.ps1` only |

After a targeted build, either run `up.ps1` or:

```powershell
podman compose up -d --force-recreate mudbrain-agent-host
```

## Local pytest (without containers)

```powershell
$env:PYTHONPATH = "C:\git\mudbrain\lib"
cd mud-manager; python -m pytest tests/
```

## Compose note

`podman compose build` does not reliably build manager/agent (repo-root context). Use `scripts/build.ps1` instead.
