from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── External API Keys ──────────────────────────────────────────────
    # Optional at load time so migrations/tests work without keys.
    # Services validate these are non-empty before making API calls.
    openai_api_key: str = ""
    rapidapi_key: str = ""
    apollo_api_key: str = ""

    # ── Database & Cache ───────────────────────────────────────────────
    postgres_url: str = "postgresql://autoapply:autoapply@postgres:5432/autoapply"
    redis_url: str = "redis://redis:6379/0"

    # ── App Settings ───────────────────────────────────────────────────
    backend_url: str = "http://backend:8000"

    # ── OpenAI Models ─────────────────────────────────────────────────
    openai_model_parse: str = "gpt-4o"
    openai_model_score: str = "gpt-4o-mini"
    openai_model_draft: str = "gpt-4o"

    # ── Search Settings ───────────────────────────────────────────────
    job_search_candidate_count: int = 50   # fetch this many, keep top 30
    job_results_per_tier: int = 10         # 10 high + 10 medium + 10 low
    job_cache_ttl_seconds: int = 7200      # 2 hours
    apollo_cache_ttl_seconds: int = 86400  # 24 hours

    # ── Upload Settings ───────────────────────────────────────────────
    max_upload_size_bytes: int = 5 * 1024 * 1024  # 5 MB


@lru_cache
def get_settings() -> Settings:
    return Settings()
