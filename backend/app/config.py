from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from backend/.env or the process environment."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Async SQLAlchemy runtime URL. Supabase uses postgresql+psycopg with
    # psycopg's async implementation.
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/partflow"
    # Optional synchronous SQLAlchemy URL for migration/admin tooling. If it is
    # blank, Alembic derives a synchronous psycopg URL from DATABASE_URL.
    DIRECT_URL: str = ""
    # Legacy alias retained for existing local tooling; not used by the app.
    DATABASE_URL_SYNC: str = ""

    # Additional allowed CORS origins (comma-separated), e.g. the local
    # Next.js dev server when it binds an arbitrary free port instead of 3000.
    # Localhost-only MVP: base allowlist below stays fixed; this extends it.
    CORS_EXTRA_ORIGINS: str = ""
    AI_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000


@lru_cache
def get_settings() -> Settings:
    return Settings()
