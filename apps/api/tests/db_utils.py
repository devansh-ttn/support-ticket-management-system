"""Helpers for tests that manage databases and run Alembic directly."""

import asyncio
import uuid
from pathlib import Path

import asyncpg
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import URL, make_url

API_ROOT = Path(__file__).resolve().parents[1]


def alembic_config(database_url: str) -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    config.attributes["url"] = database_url
    return config


def upgrade_head(database_url: str) -> None:
    command.upgrade(alembic_config(database_url), "head")


def _asyncpg_dsn(url: URL, database: str) -> str:
    return url.set(drivername="postgresql", database=database).render_as_string(hide_password=False)


async def _admin_execute(url: URL, statement: str) -> None:
    conn = await asyncpg.connect(_asyncpg_dsn(url, "postgres"))
    try:
        await conn.execute(statement)
    finally:
        await conn.close()


def create_database(database_url: str, name: str) -> str:
    """Create database `name` next to the one in `database_url`; return its URL."""
    url = make_url(database_url)
    asyncio.run(_admin_execute(url, f'CREATE DATABASE "{name}"'))
    return url.set(database=name).render_as_string(hide_password=False)


def drop_database(database_url: str, name: str) -> None:
    url = make_url(database_url)
    asyncio.run(_admin_execute(url, f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


def ensure_database(database_url: str) -> None:
    """Create the database in `database_url` if it does not exist yet."""
    url = make_url(database_url)

    async def _ensure() -> None:
        conn = await asyncpg.connect(_asyncpg_dsn(url, "postgres"))
        try:
            exists = await conn.fetchval(
                "SELECT 1 FROM pg_database WHERE datname = $1", url.database
            )
            if not exists:
                await conn.execute(f'CREATE DATABASE "{url.database}"')
        finally:
            await conn.close()

    asyncio.run(_ensure())


def unique_database_name(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def fetch_all(database_url: str, query: str) -> list[tuple[object, ...]]:
    """Run a read-only query on a real connection (outside the per-test transaction)."""
    url = make_url(database_url)

    async def _fetch() -> list[tuple[object, ...]]:
        conn = await asyncpg.connect(_asyncpg_dsn(url, str(url.database)))
        try:
            return [tuple(row) for row in await conn.fetch(query)]
        finally:
            await conn.close()

    return asyncio.run(_fetch())
