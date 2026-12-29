"""Password hashing and policy, JWT access tokens, opaque refresh tokens."""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.clock import utcnow
from app.models.user import Role

_hasher = PasswordHasher()  # argon2id with library defaults

PASSWORD_MIN = 8
PASSWORD_MAX = 128
_ALGORITHM = "HS256"
_ACCESS = "access"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


# Verified when the account does not exist, so login timing doesn't reveal which emails exist.
_DUMMY_HASH = hash_password("dummy-password-for-timing-1")


def verify_password(password: str, password_hash: str | None) -> bool:
    """Constant-effort check: a missing hash still costs one argon2 verification."""
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def password_policy_violation(password: str) -> str | None:
    """Return why `password` is unacceptable, or None. Used by request schemas."""
    if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        return f"Password must be {PASSWORD_MIN}-{PASSWORD_MAX} characters"
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return "Password must contain at least one letter and one digit"
    return None


class InvalidTokenError(Exception):
    """The access token is missing a claim, expired, tampered with, or of the wrong type."""


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    role: Role
    jti: str
    expires_at: datetime


def create_access_token(
    *, user_id: uuid.UUID, role: Role, secret: str, ttl: timedelta, now: datetime | None = None
) -> str:
    issued = now or utcnow()
    payload = {
        "sub": str(user_id),
        "role": role.value,
        "jti": uuid.uuid4().hex,
        "type": _ACCESS,
        "iat": issued,
        "exp": issued + ttl,
    }
    return jwt.encode(payload, secret, algorithm=_ALGORITHM)


def decode_access_token(token: str, *, secret: str) -> AccessClaims:
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            secret,
            algorithms=[_ALGORITHM],  # pinned: rejects `none` and algorithm confusion
            options={"require": ["sub", "role", "jti", "iat", "exp", "type"]},
        )
        if payload["type"] != _ACCESS:
            raise InvalidTokenError("wrong token type")
        return AccessClaims(
            user_id=uuid.UUID(payload["sub"]),
            role=Role(payload["role"]),
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=utcnow().tzinfo),
        )
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise InvalidTokenError(str(exc)) from exc


def new_refresh_token() -> str:
    """Opaque 256-bit random value. Only its hash is ever stored."""
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
