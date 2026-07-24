"""Async pytest fixtures: isolated SQLite DB, HTTP client, seed data."""

from __future__ import annotations

import sys
import uuid
from collections.abc import AsyncGenerator, Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import Enum as SAEnum, Uuid, event
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.security import create_access_token  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.seed import SEED_USERS, _user_orm_payload  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.models import User  # noqa: E402
from main import app  # noqa: E402


@contextmanager
def _sqlite_type_compat() -> Iterator[None]:
    """Adapt PG ENUM/UUID column types so SQLite create_all/round-trips work."""
    enum_originals: list[tuple[SAEnum, bool, bool]] = []
    uuid_originals: list[tuple[object, object]] = []
    for table in Base.metadata.tables.values():
        for column in table.columns:
            if isinstance(column.type, SAEnum):
                enum_originals.append(
                    (
                        column.type,
                        column.type.native_enum,
                        bool(getattr(column.type, "create_constraint", False)),
                    )
                )
                column.type.native_enum = False
                column.type.create_constraint = False
            if isinstance(column.type, PGUUID):
                uuid_originals.append((column, column.type))
                column.type = Uuid(as_uuid=True)
    try:
        yield
    finally:
        for enum_type, native_enum, create_constraint in enum_originals:
            enum_type.native_enum = native_enum
            enum_type.create_constraint = create_constraint
        for column, original_type in uuid_originals:
            column.type = original_type


def auth_headers_for(user: User) -> dict[str, str]:
    """Build Authorization header for a seeded user via signed JWT."""
    token = create_access_token({"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers(seed_users: list[User]) -> dict[str, dict[str, str]]:
    """Named auth header map: admin / agent / user / dana."""
    return {
        "admin": auth_headers_for(seed_users[0]),
        "agent": auth_headers_for(seed_users[1]),
        "user": auth_headers_for(seed_users[2]),
        "dana": auth_headers_for(seed_users[3]),
    }


@pytest_asyncio.fixture
async def admin_user(seed_users: list[User]) -> User:
    """Seeded ADMIN principal with a bcrypt-hashed password."""
    return seed_users[0]


@pytest_asyncio.fixture
async def agent_user(seed_users: list[User]) -> User:
    """Seeded AGENT principal with a bcrypt-hashed password."""
    return seed_users[1]


@pytest_asyncio.fixture
async def regular_user(seed_users: list[User]) -> User:
    """Seeded USER principal with a bcrypt-hashed password."""
    return seed_users[2]


@pytest.fixture
def admin_token_headers(admin_user: User) -> dict[str, str]:
    """Authorization header for the admin fixture user."""
    return auth_headers_for(admin_user)


@pytest.fixture
def agent_token_headers(agent_user: User) -> dict[str, str]:
    """Authorization header for the agent fixture user."""
    return auth_headers_for(agent_user)


@pytest.fixture
def user_token_headers(regular_user: User) -> dict[str, str]:
    """Authorization header for the regular (USER role) fixture user."""
    return auth_headers_for(regular_user)


@pytest_asyncio.fixture
async def async_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield a request-style session bound to an isolated in-memory SQLite DB."""
    with _sqlite_type_compat():
        engine = create_async_engine(
            "sqlite+aiosqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(engine.sync_engine, "connect")
        def _enable_fk(dbapi_connection: object, _connection_record: object) -> None:
            cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        session_maker = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

        async with session_maker() as session:
            yield session

        await engine.dispose()


@pytest_asyncio.fixture
async def seed_users(async_session: AsyncSession) -> list[User]:
    """Insert canonical seed users and return ORM instances."""
    users = [User(**_user_orm_payload(payload)) for payload in SEED_USERS]
    async_session.add_all(users)
    await async_session.commit()
    for user in users:
        await async_session.refresh(user)
    return users


@pytest_asyncio.fixture
async def async_client(
    async_session: AsyncSession,
) -> AsyncGenerator[AsyncClient, None]:
    """HTTPX AsyncClient wired to the FastAPI app with test DB dependency."""

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        try:
            yield async_session
        except Exception:
            await async_session.rollback()
            raise
        else:
            await async_session.commit()

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sample_ticket(
    async_client: AsyncClient,
    agent_user: User,
    user_token_headers: dict[str, str],
) -> dict[str, object]:
    """Create an OPEN ticket via the API for transition/CRUD tests."""
    response = await async_client.post(
        "/api/v1/tickets",
        headers=user_token_headers,
        json={
            "title": "Sample support ticket",
            "description": "Used by pytest fixtures for state transitions.",
            "priority": "HIGH",
            "assigned_to_id": str(agent_user.id),
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "OPEN"
    assert uuid.UUID(body["id"])
    return body
