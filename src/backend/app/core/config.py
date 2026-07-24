"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the backend service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5433/ticket_db",
        alias="DATABASE_URL",
        description="Async SQLAlchemy database URL",
    )
    app_name: str = Field(default="Support Ticket Management System", alias="APP_NAME")
    debug: bool = Field(default=False, alias="DEBUG")
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        alias="CORS_ORIGINS",
        description="Allowed browser origins for the React frontend",
    )
    run_migrations: bool = Field(default=True, alias="RUN_MIGRATIONS")
    run_seed: bool = Field(default=True, alias="RUN_SEED")
    secret_key: str = Field(
        default="dev-only-change-me-support-ticket-secret",
        alias="SECRET_KEY",
        description="HS256 signing key for JWT access tokens",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=60,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
