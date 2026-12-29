"""Authentication middleware and role guards.

Every route needs a valid access token unless its path is listed in `PUBLIC_PATHS`. The
middleware resolves the `Actor` from the database, so a deactivated user or a changed role takes
effect immediately instead of when the token expires.
"""

from collections.abc import Callable
from typing import Any

from litestar import Request
from litestar.handlers import BaseRouteHandler
from litestar.middleware import AbstractAuthenticationMiddleware, AuthenticationResult
from litestar.middleware.base import DefineMiddleware
from litestar.types import ASGIApp

from app.core.actor import Actor
from app.core.config import Settings
from app.core.errors import ForbiddenError, UnauthenticatedError
from app.core.security import InvalidTokenError, decode_access_token
from app.core.types import AnyConnection
from app.models.user import Role
from app.repositories.user import UserRepository

PUBLIC_PATHS = [
    r"^/api/v1/health",
    r"^/api/v1/auth/(register|login|refresh|logout)$",
    r"^/schema",
]


def build_auth_middleware(settings: Settings) -> DefineMiddleware:
    return DefineMiddleware(JWTAuthMiddleware, settings=settings, exclude=PUBLIC_PATHS)


class JWTAuthMiddleware(AbstractAuthenticationMiddleware):
    def __init__(self, app: ASGIApp, settings: Settings, exclude: list[str]) -> None:
        super().__init__(app, exclude=exclude)
        self.settings = settings

    async def authenticate_request(self, connection: AnyConnection) -> AuthenticationResult:
        header = connection.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise UnauthenticatedError
        try:
            claims = decode_access_token(token, secret=self.settings.secret_key.get_secret_value())
        except InvalidTokenError as exc:
            raise UnauthenticatedError from exc
        async with connection.app.state.session_factory() as session:
            user = await UserRepository(session).get(claims.user_id)
        if user is None or not user.is_active:
            raise UnauthenticatedError
        return AuthenticationResult(user=Actor(id=user.id, role=user.role), auth=claims)


def require_roles(*roles: Role) -> Callable[[AnyConnection, BaseRouteHandler], None]:
    """Route guard: only the listed roles pass. Services still enforce their own rules."""

    def guard(connection: AnyConnection, _: BaseRouteHandler) -> None:
        actor: Actor = connection.user
        if actor.role not in roles:
            raise ForbiddenError

    return guard


def provide_actor(request: Request[Any, Any, Any]) -> Actor:
    """Dependency `actor`: the caller resolved by the middleware. Only for authenticated routes."""
    actor: Actor = request.user
    return actor
