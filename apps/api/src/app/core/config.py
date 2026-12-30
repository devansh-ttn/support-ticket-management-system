from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_PREFIXES = ("replace-with", "change-me", "changeme", "secret")
_DEFAULT_SEED_PASSWORDS = frozenset({"ChangeMe123", "changeme", "password", "Password123"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        # Validation errors must never echo the raw input: it contains secrets.
        hide_input_in_errors=True,
    )

    # `production` turns on startup safety checks and hides the OpenAPI docs.
    environment: Literal["development", "production"] = "development"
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

    # Browser origins allowed cross-origin (comma separated). Empty means same-origin only.
    cors_allowed_origins: str = ""

    # Connection pool sizing (per API process).
    db_pool_size: int = Field(default=5, gt=0)
    db_max_overflow: int = Field(default=10, ge=0)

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

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @model_validator(mode="after")
    def _check_safe_for_environment(self) -> "Settings":
        if "*" in self.cors_origins:
            raise ValueError("CORS_ALLOWED_ORIGINS must be an explicit allow-list, not '*'")
        if self.environment != "production":
            return self
        problems: list[str] = []
        if self.secret_key.get_secret_value().lower().startswith(_PLACEHOLDER_PREFIXES):
            problems.append("SECRET_KEY is a placeholder")
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE must be true")
        password = self.seed_user_password
        if password is not None and password.get_secret_value() in _DEFAULT_SEED_PASSWORDS:
            problems.append("SEED_USER_PASSWORD is a default dev password")
        if problems:
            # Messages never include the secret values themselves.
            raise ValueError("unsafe production configuration: " + "; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from the environment
