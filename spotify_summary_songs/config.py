from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Spotify API (Client Credentials flow)
    SPOTIFY_CLIENT_ID: str
    SPOTIFY_CLIENT_SECRET: str

    # Database
    DATABASE_URL: str = (
        "postgresql+psycopg2://postgres:postgres@localhost:5432/spotify_summary"
    )

    # Summarization
    SUMMARY_PROVIDER: str = "openai"  # one of: "openai", "local"
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Local LLM (e.g., LM Studio server)
    LOCAL_LLM_BASE_URL: str = "http://127.0.0.1:1234"
    LOCAL_LLM_MODEL: str = "qwen/qwen3-vl-8b"
    LOCAL_LLM_TEMPERATURE: float = 0.3

    # Lyrics provider
    LRCLIB_BASE_URL: str = "https://lrclib.net/api"

    LOG_LEVEL: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
