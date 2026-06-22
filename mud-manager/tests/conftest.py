import os

# Set required env vars before any service module is imported.
# These are never used for real connections in unit tests — they just
# satisfy pydantic-settings' required-field validation at import time.
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
os.environ.setdefault("MANAGER_URL", "http://localhost:8000")
os.environ.setdefault("MUD_HOST", "localhost")
