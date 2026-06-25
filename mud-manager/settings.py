from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    llm_model: str = "claude-haiku-4-5-20251001"
    output_token_weight: float = 5.0
    mud_host: str = "mudbrain-mud-server"
    mud_port: int = 4000
    observer_password: str = "mudwatcher"
    agent_session_timeout_seconds: int = 60


settings = Settings()
