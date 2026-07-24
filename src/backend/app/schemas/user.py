"""Pydantic schemas for user responses and admin user creation."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import UserRole


class UserRead(BaseModel):
    """Public user summary (never includes password hashes)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    role: UserRole
    is_active: bool = True
    created_at: datetime | None = None


class UserCreate(BaseModel):
    """Admin-only payload for creating a user with a hashed password."""

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.USER
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class UserUpdate(BaseModel):
    """Admin-only partial update for profile, role, or active flag."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: UserRole | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def strip_optional_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class Token(BaseModel):
    """OAuth2 access-token response."""

    access_token: str
    token_type: str = "bearer"


class LoginJSON(BaseModel):
    """JSON login body; ``email`` preferred, ``username`` accepted as alias."""

    password: str = Field(min_length=1)
    email: EmailStr | None = None
    username: str | None = None

    def resolve_username(self) -> str:
        """Return email/username used as the login identifier."""
        value = (self.email or self.username or "").strip()
        if not value:
            raise ValueError("email or username is required")
        return value
