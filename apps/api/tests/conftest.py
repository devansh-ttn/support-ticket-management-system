"""Shared fixtures.

Database strategy (see test-strategy.md): one real Postgres. The schema is created once per
session through Alembic `upgrade head`. Each test runs inside a transaction on a single
connection that is rolled back afterwards; code under test that commits only releases a
SAVEPOINT (`join_transaction_mode="create_savepoint"`).
"""

import os
from collections.abc import AsyncGenerator, Generator

import httpx
import pytest
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from tests.factories import TEST_SECRET_KEY

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://tickets:tickets@localhost:5433/tickets_test"
)
# Must be set before `app.main` is imported anywhere: it builds the default app at import time.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("LOG_FORMAT", "console")
os.environ["SECRET_KEY"] = TEST_SECRET_KEY

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from tests.db_utils import (  # noqa: E402
    create_database,
    drop_database,
    ensure_database,
    unique_database_name,
    upgrade_head,
)


@pytest.fixture(scope="session")
def database_url() -> str:
    ensure_database(TEST_DATABASE_URL)
    upgrade_head(TEST_DATABASE_URL)
    return TEST_DATABASE_URL


@pytest.fixture
def scratch_database(database_url: str) -> Generator[str]:
    """An empty throwaway database, for tests that migrate or seed for real."""
    name = unique_database_name("scratch")
    url = create_database(database_url, name)
    try:
        yield url
    finally:
        drop_database(database_url, name)


@pytest.fixture
async def db_connection(database_url: str) -> AsyncGenerator[AsyncConnection]:
    engine = create_async_engine(database_url, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            yield connection
        finally:
            await transaction.rollback()
    await engine.dispose()


@pytest.fixture
def session_factory(db_connection: AsyncConnection) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        bind=db_connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    )


@pytest.fixture
async def db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession]:
    async with session_factory() as session:
        yield session


@pytest.fixture
def app_settings(database_url: str) -> Settings:
    """Override in a test module to change settings for its `client`."""
    return Settings(database_url=database_url)


@pytest.fixture
async def client(
    session_factory: async_sessionmaker[AsyncSession], app_settings: Settings
) -> AsyncGenerator[httpx.AsyncClient]:
    """HTTP client whose requests share the test's rolled-back transaction.

    Litestar's AsyncTestClient runs the app on a separate portal thread/loop, and an asyncpg
    connection cannot cross event loops. So DB-backed tests drive the ASGI app in-process on
    the test's own loop with httpx. Tests that need no shared connection can use AsyncTestClient.
    """
    app = create_app(app_settings, session_factory=session_factory)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as http:
        yield http
