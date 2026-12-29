import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.clock import utcnow
from app.core.config import Settings
from app.core.errors import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    UnauthenticatedError,
)
from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from app.models.session import UserSession
from app.models.user import Role, User
from app.repositories.session import SessionRepository
from app.repositories.user import UserRepository


@dataclass(frozen=True)
class ClientInfo:
    user_agent: str | None = None
    ip: str | None = None


@dataclass(frozen=True)
class IssuedTokens:
    access_token: str
    refresh_token: str
    expires_in: int
    user: User


class AuthService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.users = UserRepository(session)
        self.sessions = SessionRepository(session)

    async def register(self, *, name: str, email: str, password: str) -> User:
        """Create a `user`-role account. The role is never taken from the caller (FR-1)."""
        email = email.strip().lower()
        if await self.users.get_by_email(email) is not None:
            raise EmailAlreadyRegisteredError
        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=name.strip(),
            role=Role.USER,
        )
        try:
            # Savepoint, so losing a race on the unique index leaves the transaction usable.
            async with self.session.begin_nested():
                await self.users.add(user)
        except IntegrityError as exc:
            raise EmailAlreadyRegisteredError from exc
        return user

    async def login(self, *, email: str, password: str, client: ClientInfo) -> IssuedTokens:
        user = await self.users.get_by_email(email)
        # Always verify, even for unknown emails, and give one error for every failure mode.
        password_ok = verify_password(password, user.password_hash if user else None)
        if user is None or not password_ok or not user.is_active:
            raise InvalidCredentialsError
        return self._issue(user, family_id=uuid.uuid4(), client=client)

    async def refresh(self, refresh_token: str | None, client: ClientInfo) -> IssuedTokens:
        """Rotate the refresh token. Reusing a rotated one revokes the whole family."""
        if not refresh_token:
            raise UnauthenticatedError
        now = utcnow()
        current = await self.sessions.get_by_token_hash(
            hash_refresh_token(refresh_token), for_update=True
        )
        if current is None or current.revoked_at is not None or current.expires_at <= now:
            raise UnauthenticatedError
        if current.rotated_at is not None:
            await self._revoke_and_commit(current.family_id)
            raise UnauthenticatedError
        user = await self.users.get(current.user_id)
        if user is None or not user.is_active:
            await self._revoke_and_commit(current.family_id)
            raise UnauthenticatedError
        current.rotated_at = now
        return self._issue(user, family_id=current.family_id, client=client)

    async def logout(self, refresh_token: str | None) -> None:
        """Invalidate the session server-side. Idempotent: unknown tokens are ignored."""
        if not refresh_token:
            return
        current = await self.sessions.get_by_token_hash(hash_refresh_token(refresh_token))
        if current is not None:
            await self.sessions.revoke_family(current.family_id, utcnow())

    async def me(self, actor: Actor) -> User:
        user = await self.users.get(actor.id)
        if user is None or not user.is_active:
            raise UnauthenticatedError
        return user

    async def _revoke_and_commit(self, family_id: uuid.UUID) -> None:
        # The caller raises right after, and the request session rolls back on exceptions.
        # Commit here so the revocation survives that rollback.
        await self.sessions.revoke_family(family_id, utcnow())
        await self.session.commit()

    def _issue(self, user: User, *, family_id: uuid.UUID, client: ClientInfo) -> IssuedTokens:
        now = utcnow()
        refresh_token = new_refresh_token()
        self.session.add(
            UserSession(
                user_id=user.id,
                family_id=family_id,
                refresh_token_hash=hash_refresh_token(refresh_token),
                user_agent=client.user_agent[:512] if client.user_agent else None,
                ip=client.ip,
                expires_at=now + timedelta(days=self.settings.refresh_ttl_days),
            )
        )
        ttl = timedelta(minutes=self.settings.access_ttl_min)
        access_token = create_access_token(
            user_id=user.id,
            role=user.role,
            secret=self.settings.secret_key.get_secret_value(),
            ttl=ttl,
            now=now,
        )
        return IssuedTokens(access_token, refresh_token, int(ttl.total_seconds()), user)
