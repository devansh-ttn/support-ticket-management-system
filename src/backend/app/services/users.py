"""User lookup and admin mutation helpers."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, NotFoundError
from app.core.security import get_password_hash
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


async def get_user_or_404(session: AsyncSession, user_id: uuid.UUID) -> User:
    """Return a user by id or raise NotFoundError."""
    user = await session.get(User, user_id)
    if user is None:
        raise NotFoundError(f"User {user_id} not found")
    return user


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    """Return a user by normalized email, if present."""
    result = await session.execute(select(User).where(User.email == email.lower()))
    return result.scalar_one_or_none()


async def list_users(session: AsyncSession) -> list[User]:
    """Return all users ordered by name."""
    result = await session.execute(select(User).order_by(User.name))
    return list(result.scalars().all())


async def create_user(session: AsyncSession, payload: UserCreate) -> User:
    """Persist a new user with a bcrypt password hash."""
    email = str(payload.email).lower()
    if await get_user_by_email(session, email) is not None:
        raise AppError("Email already registered", status_code=409, code="EMAIL_TAKEN")

    user = User(
        name=payload.name,
        email=email,
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        is_active=payload.is_active,
    )
    session.add(user)
    await session.flush()
    return user


async def update_user(
    session: AsyncSession,
    user_id: uuid.UUID,
    payload: UserUpdate,
) -> User:
    """Apply an admin partial update; re-hash password when provided."""
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise AppError("At least one field must be provided", status_code=400)

    user = await get_user_or_404(session, user_id)
    if "email" in data and data["email"] is not None:
        email = str(data["email"]).lower()
        existing = await get_user_by_email(session, email)
        if existing is not None and existing.id != user.id:
            raise AppError("Email already registered", status_code=409, code="EMAIL_TAKEN")
        data["email"] = email

    if "password" in data:
        password = data.pop("password")
        if password is not None:
            data["hashed_password"] = get_password_hash(password)

    for field, value in data.items():
        setattr(user, field, value)
    await session.flush()
    return user
