from collections.abc import AsyncGenerator

import pytest
from litestar.datastructures import State
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.session import provide_session
from app.models.user import User
from tests.factories import make_user


async def _emails(session: AsyncSession) -> list[str]:
    return list((await session.scalars(select(User.email).order_by(User.email))).all())


async def _open(
    factory: async_sessionmaker[AsyncSession],
) -> tuple[AsyncGenerator[AsyncSession], AsyncSession]:
    gen = provide_session(State({"session_factory": factory}))
    return gen, await anext(gen)


async def test_commits_when_handler_succeeds(
    session_factory: async_sessionmaker[AsyncSession], db_session: AsyncSession
) -> None:
    gen, session = await _open(session_factory)
    session.add(make_user(email="kept@example.test"))
    await session.flush()
    await anext(gen, None)  # handler finished -> commit

    assert "kept@example.test" in await _emails(db_session)


async def test_rolls_back_when_handler_raises(
    session_factory: async_sessionmaker[AsyncSession], db_session: AsyncSession
) -> None:
    before = await db_session.scalar(select(func.count()).select_from(User))
    gen, session = await _open(session_factory)
    session.add(make_user(email="dropped@example.test"))
    await session.flush()

    with pytest.raises(RuntimeError):
        await gen.athrow(RuntimeError("boom"))

    assert "dropped@example.test" not in await _emails(db_session)
    assert await db_session.scalar(select(func.count()).select_from(User)) == before
