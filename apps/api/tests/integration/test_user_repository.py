import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import Role
from app.repositories.user import UserRepository
from tests.factories import make_user


async def test_add_get_list_delete(db_session: AsyncSession) -> None:
    repo = UserRepository(db_session)
    user = await repo.add(make_user(role=Role.AGENT))

    assert user.id is not None
    assert user.created_at is not None
    assert user.is_active is True
    assert await repo.get(user.id) is user
    assert user in await repo.list(limit=1000)

    await repo.delete(user)
    assert await repo.get(user.id) is None


async def test_get_by_email_is_case_insensitive(db_session: AsyncSession) -> None:
    repo = UserRepository(db_session)
    user = await repo.add(make_user(email="Mixed.Case@Example.test"))

    assert await repo.get_by_email("  mixed.case@example.TEST ") is user
    assert await repo.get_by_email("nobody@example.test") is None


async def test_email_unique_ignoring_case(db_session: AsyncSession) -> None:
    repo = UserRepository(db_session)
    await repo.add(make_user(email="dup@example.test"))

    with pytest.raises(IntegrityError):
        async with db_session.begin_nested():
            await repo.add(make_user(email="DUP@example.test"))
