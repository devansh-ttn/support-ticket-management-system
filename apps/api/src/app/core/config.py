from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["json", "console"] = "json"

    # Required: e.g. postgresql+asyncpg://user:pass@host:5432/dbname
    database_url: str

    # Required, no default: signs access JWTs. Generate with `openssl rand -hex 32`.
    secret_key: SecretStr = Field(min_length=32)
    access_ttl_min: int = Field(default=15, gt=0)
    refresh_ttl_days: int = Field(default=7, gt=0)
    # The refresh cookie is `Secure`; set COOKIE_SECURE=false only for local plain-http dev.
    cookie_secure: bool = True
    # Per client IP, shared by login and register.
    auth_rate_limit_per_minute: int = Field(default=10, gt=0)

    # CSV export: hard row cap and per-query statement timeout (ms) so one export can't hog the DB.
    export_max_rows: int = Field(default=100_000, gt=0)
    export_statement_timeout_ms: int = Field(default=30_000, gt=0)

    # Dev/demo seed accounts, "email:role:Full Name" entries separated by commas.
    seed_users: str = (
        "admin@example.com:admin:Admin User,"
        "agent@example.com:agent:Agent User,"
        "user@example.com:user:Regular User"
    )
    # No default on purpose: seeding fails loudly instead of using a guessable password.
    seed_user_password: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from the environment
