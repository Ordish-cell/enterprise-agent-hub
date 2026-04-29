from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Enterprise Multi-Agent Workflow Hub"
    app_env: str = "dev"
    database_url: str = "sqlite:///./.data/agent_hub.db"
    use_mock_llm: bool = True
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    default_top_k: int = 6
    max_chunk_chars: int = 900
    chunk_overlap_chars: int = 160
    allow_public_demo: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
