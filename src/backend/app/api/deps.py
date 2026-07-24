"""Shared FastAPI dependencies for DB sessions and JWT/RBAC guards."""

from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator, Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

__all__ = [
    "AsyncGenerator",
    "AsyncSession",
    "RequireRole",
    "get_current_user",
    "get_db",
    "oauth2_scheme",
]


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Decode Bearer JWT and return the active user, or raise 401."""
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        subject = payload.get("sub")
        if subject is None:
            raise credentials_exc
        user_id = uuid.UUID(str(subject))
    except (JWTError, ValueError) as exc:
        raise credentials_exc from exc

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_exc
    return user


class RequireRole:
    """Factory dependency that enforces ``current_user.role`` membership."""

    def __init__(self, allowed_roles: list[UserRole | str]) -> None:
        self.allowed_roles = {
            role if isinstance(role, UserRole) else UserRole(role)
            for role in allowed_roles
        }

    async def __call__(
        self,
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user


def role_required(*roles: UserRole | str) -> Callable[..., User]:
    """Shorthand dependency factory for route annotations."""
    return RequireRole(list(roles))
