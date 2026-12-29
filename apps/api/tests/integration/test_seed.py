import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import cli
from app.core.config import get_settings
from app.models.user import Role, User
from app.services.seed import SeedUser, seed_users
from tests.db_utils import fetch_all

SPECS = [
    SeedUser("Admin@Example.test", Role.ADMIN, "Admin"),
    SeedUser("agent@example.test", Role.AGENT, "Agent"),
    SeedUser("user@example.test", Role.USER, "User"),
]


async def _count(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(User)) or 0


async def test_seed_creates_missing_accounts_with_hashed_password(db_session: AsyncSession) -> None:
    before = await _count(db_session)
    created = await seed_users(db_session, SPECS, "Secret123")

    assert created == ["admin@example.test", "agent@example.test", "user@example.test"]
    assert await _count(db_session) == before + 3
    admin = await db_session.scalar(select(User).where(User.email == "admin@example.test"))
    assert admin is not None
    assert admin.role is Role.ADMIN
    assert admin.is_active
    assert admin.password_hash.startswith("$argon2id$")
    assert "Secret123" not in admin.password_hash


async def test_seed_is_idempotent(db_session: AsyncSession) -> None:
    await seed_users(db_session, SPECS, "Secret123")
    snapshot = (await db_session.execute(select(User.email, User.password_hash))).all()

    again = await seed_users(db_session, SPECS, "Different456")

    assert again == []
    assert (await db_session.execute(select(User.email, User.password_hash))).all() == snapshot


def test_cli_seed_end_to_end_and_rerun(
    scratch_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", scratch_database)
    monkeypatch.setenv("SEED_USER_PASSWORD", "Secret123")
    get_settings.cache_clear()
    from tests.db_utils import upgrade_head

    upgrade_head(scratch_database)
    try:
        assert cli.main(["seed"]) == 0
        first = fetch_all(
            scratch_database, "SELECT email, role, password_hash FROM users ORDER BY 1"
        )
        assert [(r[0], r[1]) for r in first] == [
            ("admin@example.com", "admin"),
            ("agent@example.com", "agent"),
            ("user@example.com", "user"),
        ]

        assert cli.main(["seed"]) == 0
        assert (
            fetch_all(scratch_database, "SELECT email, role, password_hash FROM users ORDER BY 1")
            == first
        )
    finally:
        get_settings.cache_clear()


def test_cli_seed_fails_without_password(
    scratch_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", scratch_database)
    monkeypatch.delenv("SEED_USER_PASSWORD", raising=False)
    get_settings.cache_clear()
    try:
        assert cli.main(["seed"]) == 1
    finally:
        get_settings.cache_clear()


def test_cli_seed_fails_on_bad_seed_users(
    scratch_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", scratch_database)
    monkeypatch.setenv("SEED_USER_PASSWORD", "Secret123")
    monkeypatch.setenv("SEED_USERS", "broken-entry")
    get_settings.cache_clear()
    try:
        assert cli.main(["seed"]) == 1
    finally:
        get_settings.cache_clear()
