# Docker

## Services

```
mud-server      MUD server (CircleMUD 3.1, built from source)
mud-manager     lifecycle, LLM broker (via LiteLLM), news generation
agent-host      one agent per replica (scale N)
postgres        central database
```

## Python stack

Both Python services share `asyncpg` for postgres. Each has its own dependencies:

```
mud-manager:   fastapi  uvicorn[standard]  asyncpg  litellm
agent-host:    fastapi  uvicorn[standard]  asyncpg  websockets  telnetlib3
```

See [mud_manager.md](mud_manager.md) and [agent_host.md](agent_host.md) for rationale.

LLM inference runs via the Claude API — no local inference container needed. To add local inference in future, configure LiteLLM with a local Ollama base URL and add an ollama service.

## Compose

```yaml
version: '3.8'

services:
  mud-server:
    build: ./mud-server
    ports:
      - "4000:4000"
    networks:
      - mud-network

  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: mudbrain
      POSTGRES_USER: mudbrain
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres-data:/var/lib/postgresql/data
    networks:
      - mud-network

  mud-manager:
    build: ./mud-manager
    environment:
      DATABASE_URL: postgresql://mudbrain:${POSTGRES_PASSWORD}@postgres/mudbrain
      MUD_HOST: mud-server
      MUD_PORT: 4000
      LLM_MODEL: claude-haiku-4-5-20251001
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
    depends_on:
      - postgres
      - mud-server
    networks:
      - mud-network

  agent-host:
    build: ./agent-host
    environment:
      DATABASE_URL: postgresql://mudbrain:${POSTGRES_PASSWORD}@postgres/mudbrain
      MUD_HOST: mud-server
      MUD_PORT: 4000
      BROKER_URL: ws://mud-manager:8000/broker
    depends_on:
      - mud-manager
    deploy:
      replicas: 3
      restart_policy:
        condition: on-failure
    networks:
      - mud-network

networks:
  mud-network:
    driver: bridge

volumes:
  postgres-data:
```

## Scaling

`agent-host` replicas (`N`) is the only scaling dimension. Increase to run more agents. LLM concurrency is handled by the Claude API.

## Developer Hardware

No GPU or high-spec CPU needed. The stack is lightweight — mud-server, mud-manager, postgres, and N agent-host containers. An i7 laptop with 8GB RAM is sufficient for 3–5 agents.

Estimated Claude API cost: ~$2–4/hour for 3 agents using `claude-haiku-4-5-20251001`.

## Health Checks

Each service exposes `GET /health`. mud-manager polls agent-host instances periodically. Failed containers are restarted by Docker's restart policy.

```dockerfile
# agent-host Dockerfile
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
```
