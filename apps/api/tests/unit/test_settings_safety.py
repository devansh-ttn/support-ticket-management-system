import pytest
from pydantic import ValidationError

from app.core.config import Settings

_DB = "postgresql+asyncpg://u:p@localhost:5432/db"
_GOOD_KEY = "k" * 40
_DEFAULT_PW = "ChangeMe123"
_UNIQUE_PW = "a-Long-unique-pass-9"
_PLACEHOLDER_KEY = "replace-with-output-of-openssl-rand-hex-32"


def _prod(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "database_url": _DB,
        "secret_key": _GOOD_KEY,
        "environment": "production",
        **overrides,
    }
    return Settings(**values)  # type: ignore[arg-type]  # test helper builds kwargs dynamically


def test_production_accepts_a_safe_configuration() -> None:
    settings = _prod(seed_user_password=_UNIQUE_PW)
    assert settings.environment == "production"


@pytest.mark.parametrize(
    ("overrides", "fragment"),
    [
        ({"secret_key": _PLACEHOLDER_KEY}, "SECRET_KEY"),
        ({"secret_key": "short"}, "secret_key"),
        ({"cookie_secure": False}, "COOKIE_SECURE"),
        ({"seed_user_password": _DEFAULT_PW}, "SEED_USER_PASSWORD"),
        ({"cors_allowed_origins": "*"}, "CORS_ALLOWED_ORIGINS"),
    ],
)
def test_production_refuses_unsafe_config(overrides: dict[str, object], fragment: str) -> None:
    with pytest.raises(ValidationError) as exc:
        _prod(**overrides)
    assert fragment in str(exc.value)


def test_error_message_never_contains_the_secret() -> None:
    with pytest.raises(ValidationError) as exc:
        _prod(seed_user_password=_DEFAULT_PW)
    assert _DEFAULT_PW not in str(exc.value)


def test_development_allows_placeholders_but_never_wildcard_cors() -> None:
    dev = Settings(
        database_url=_DB,
        secret_key=_PLACEHOLDER_KEY,
        cookie_secure=False,
    )
    assert dev.environment == "development"
    with pytest.raises(ValidationError):
        Settings(database_url=_DB, secret_key=_GOOD_KEY, cors_allowed_origins="https://a.test,*")


def test_cors_origins_are_parsed_and_trimmed() -> None:
    settings = Settings(
        database_url=_DB,
        secret_key=_GOOD_KEY,
        cors_allowed_origins=" https://a.test , https://b.test,",
    )
    assert settings.cors_origins == ["https://a.test", "https://b.test"]
