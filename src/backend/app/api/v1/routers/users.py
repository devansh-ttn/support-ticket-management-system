"""User directory and admin user-management endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireRole
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services import users as user_service

router = APIRouter(prefix="/users", tags=["users"])

_AdminOnly = RequireRole([UserRole.ADMIN])
_StaffOnly = RequireRole([UserRole.ADMIN, UserRole.AGENT])


@router.post("", response_model=UserRead, status_code=201)
async def create_user(
    payload: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(_AdminOnly)],
) -> UserRead:
    """Create a user (Admin only). Password is hashed before persistence."""
    user = await user_service.create_user(db, payload)
    return UserRead.model_validate(user)


@router.get("", response_model=list[UserRead])
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(_StaffOnly)],
) -> list[UserRead]:
    """List users for assignment dropdowns (Admin/Agent only)."""
    users = await user_service.list_users(db)
    return [UserRead.model_validate(user) for user in users]


@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(_AdminOnly)],
) -> UserRead:
    """Return a single user (Admin only)."""
    user = await user_service.get_user_or_404(db, user_id)
    return UserRead.model_validate(user)


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(_AdminOnly)],
) -> UserRead:
    """Update user details/role (Admin only)."""
    user = await user_service.update_user(db, user_id, payload)
    return UserRead.model_validate(user)
