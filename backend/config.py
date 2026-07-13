"""Central configuration for JobPilot, loaded from environment / .env."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings. All values overridable via .env or env vars."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "JobPilot"
    debug: bool = False
    database_url: str = "sqlite:///./jobpilot.db"

    # Auth (Milestone 5)
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60 * 24
    algorithm: str = "HS256"

    # LLM providers (optional; everything degrades gracefully without them)
    openai_api_key: str = ""
    gemini_api_key: str = ""
    llm_provider: str = "auto"  # auto | openai | gemini | none

    # Optional aggregator sources
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    jsearch_api_key: str = ""

    # Matching
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    matcher_backend: str = "auto"  # auto | sbert | tfidf | hashing

    # Vector store / RAG
    vectorstore_dir: str = "./data/chroma"

    # API rate limiting
    rate_limit: str = "60/minute"

    # Frontend
    api_base_url: str = "http://localhost:8000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
