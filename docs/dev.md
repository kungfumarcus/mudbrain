# Local development

## Python path

Shared MUD code lives in `lib/mudbrain_mud/`. Both services import it as a package.

From repo root:

```powershell
$env:PYTHONPATH = "C:\git\mudbrain\lib"
cd mud-manager
pytest
```

Or from bash:

```bash
export PYTHONPATH="$(pwd)/lib"
cd mud-manager && pytest
cd ../agent-host && pytest
```

Docker builds set `PYTHONPATH=/app` and copy `lib/mudbrain_mud` into the image.

## Database

After schema changes, reset volumes:

```bash
docker compose down -v
docker compose up --build
```

## MUD world files

`docker-compose.yml` mounts `./mud-server/world` into the mud-server container. Edit zone/mob/obj files, then restart mud-server:

```bash
docker compose restart mudbrain-mud-server
```

C source patches require `docker compose build mudbrain-mud-server`.
