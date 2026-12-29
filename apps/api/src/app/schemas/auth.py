import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints, field_validator

from app.core.security import PASSWORD_MAX, password_policy_violation
from app.models.user import Role, User

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]


class RegisterRequest(BaseModel):
    name: Name
    email: EmailStr = Field(max_length=320)
    password: str

    @field_validator("password")
    @classmethod
    def _check_password(cls, value: str) -> str:
        if (problem := password_policy_violation(value)) is not None:
            raise ValueError(problem)
        return value


class LoginRequest(BaseModel):
    # Deliberately no policy checks: a login failure must look the same for any input.
    email: str = Field(min_length=1, max_length=320)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX)


class UserOut(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    role: Role
    created_at: datetime

    @classmethod
    def from_user(cls, user: User) -> "UserOut":
        return cls(
            id=user.id,
            name=user.full_name,
            email=user.email,
            role=user.role,
            created_at=user.created_at,
        )


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105  # OAuth2 token type, not a secret
    expires_in: int
    user: UserOut


class MessageOut(BaseModel):
    message: str
