from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["json", "console"] = "json"

    # Required: e.g. postgresql+asyncpg://user:pass@host:5432/dbname
    database_url: str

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
