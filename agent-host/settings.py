from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    manager_url: str
    mud_host: str = "mudbrain-mud-server"
    mud_port: int = 4000
    agent_token_budget_per_second: float = 167.0
    output_token_weight: float = 5.0  # output costs 5x input (Haiku pricing ratio)


settings = Settings()
