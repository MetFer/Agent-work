from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    app_env: str = "dev"
    app_name: str = "agent-workbench"
    allow_origins: str = "http://localhost:5173"

    database_url: str = "postgresql+psycopg://agent:agent@postgres:5432/agent_workbench"

    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/0"

    llm_provider: str = "mock"
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None

    embed_provider: str = "mock"
    embed_base_url: str | None = None
    embed_api_key: str | None = None
    embed_model: str | None = None
    embed_dim: int = 1536

    web_fetch_timeout_s: int = 20
    user_agent: str = "agent-workbench/0.1"


settings = Settings()  # singleton
