from typing import List, Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: Optional[str] = None
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    judge_model: str = "claude-sonnet-4-6"
    default_agent_model: str = "claude-haiku-4-5-20251001"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/regression_detector"

    cors_origins: str = "http://localhost:3000"

    @property
    def async_database_url(self) -> str:
        url = self.database_url
        if url.startswith("postgresql://") or url.startswith("postgres://"):
            url = url.replace("://", "+asyncpg://", 1)
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    model_config = {"env_file": ".env", "case_sensitive": False}


settings = Settings()
