"""Auth token and current-user endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import LoginJSON, Token, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


async def _authenticate(db: AsyncSession, username: str, password: str) -> User:
    """Validate credentials and return the active user or raise 401."""
    result = await db.execute(select(User).where(User.email == username.strip().lower()))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def _token_for(user: User) -> Token:
    return Token(access_token=create_access_token({"sub": str(user.id)}))


@router.post("/login", response_model=Token)
async def login(request: Request, db: AsyncSession = Depends(get_db)) -> Token:
    """Authenticate via OAuth2 form or JSON body; return a Bearer access token."""
    content_type = (request.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        raw: dict[str, Any] = await request.json()
        payload = LoginJSON.model_validate(raw)
        try:
            username = payload.resolve_username()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        password = payload.password
    else:
        form = await request.form()
        username = str(form.get("username") or "").strip()
        password = str(form.get("password") or "")
        if not username or not password:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="username and password are required",
            )

    user = await _authenticate(db, username.lower(), password)
    return _token_for(user)


@router.post("/login/form", response_model=Token, include_in_schema=False)
async def login_form(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db),
) -> Token:
    """Form-only login kept for clients that post classic OAuth2 fields."""
    user = await _authenticate(db, form_data.username.lower(), form_data.password)
    return _token_for(user)


@router.get("/me", response_model=UserRead)
async def read_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    """Return the authenticated user profile."""
    return UserRead.model_validate(current_user)
