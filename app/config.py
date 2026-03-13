from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = ConfigDict(env_file=".env")

    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@db:5432/deribit_prices"
    )
    celery_broker_url: str = "redis://redis:6379/0"
    deribit_base_url: str = "https://www.deribit.com/api/v2"


settings = Settings()
