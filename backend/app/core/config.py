from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    app_name: str = "RouteX"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: list[str] = [
        "http://localhost:3000",
        "https://route-x-sand.vercel.app",
    ]

    database_url: str = "postgresql+psycopg://routex:change-me@localhost:5432/routex"
    redis_url: str = "redis://localhost:6379/0"

    # Optional provider keys — local dev and health checks must work without them
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    anthropic_api_key: str | None = None
    nvidia_api_key: str | None = None
    groq_api_key: str | None = None

    # Optional Langfuse observability
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_host: str | None = None

    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_ENV), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()


_RUNTIME_PROVIDER_KEYS: dict[str, str] = {}


def set_provider_key(provider: str, api_key: str) -> None:
    """Store a runtime provider API key server-side without logging it."""
    normalized = provider.lower().strip()
    cleaned = api_key.strip()
    if cleaned:
        _RUNTIME_PROVIDER_KEYS[normalized] = cleaned
    else:
        _RUNTIME_PROVIDER_KEYS.pop(normalized, None)


def get_effective_provider_key(provider: str, settings: Settings) -> str | None:
    """Return runtime-supplied key if set, otherwise fall back to Settings."""
    normalized = provider.lower().strip()
    if normalized in _RUNTIME_PROVIDER_KEYS:
        return _RUNTIME_PROVIDER_KEYS[normalized]
    return getattr(settings, f"{normalized}_api_key", None)
