from typing import Any

from litestar import Litestar, Router
from litestar.app import DEFAULT_OPENAPI_CONFIG
from litestar.config.cors import CORSConfig
from litestar.datastructures import State
from litestar.di import Provide
from litestar.plugins.pydantic import PydanticPlugin
from litestar.types import LifeSpanReceive, LifeSpanScope, LifeSpanSend, Receive, Scope, Send
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.auth import build_auth_middleware, provide_actor
from app.core.config import Settings, get_settings
from app.core.errors import EXCEPTION_HANDLERS
from app.core.logging import configure_logging
from app.core.rate_limit import build_rate_limit_middleware
from app.core.request_context import run_with_request_context
from app.core.security_headers import run_with_security_headers
from app.db.session import build_engine, build_session_factory, provide_session
from app.routers.auth import AuthController
from app.routers.comments import CommentController
from app.routers.health import HealthController
from app.routers.tickets import TicketController
from app.routers.users import UserController


class TicketApp(Litestar):
    """Litestar app that gives every HTTP request an id, a log context, an access-log line and
    security headers, including for unmatched routes and error responses."""

    async def __call__(
        self,
        scope: Scope | LifeSpanScope,
        receive: Receive | LifeSpanReceive,
        send: Send | LifeSpanSend,
    ) -> None:
        inner = super().__call__

        async def with_context(s: Any, r: Any, snd: Any) -> None:
            await run_with_request_context(inner, s, r, snd)

        await run_with_security_headers(with_context, scope, receive, send)


def create_app(
    settings: Settings | None = None,
    *,
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> Litestar:
    """Build the app. Tests pass `session_factory` to share a rolled-back transaction."""
    settings = settings or get_settings()
    configure_logging(settings)
    engine: AsyncEngine | None = None

    async def on_startup(app: Litestar) -> None:
        nonlocal engine
        engine = build_engine(
            settings.database_url,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
        )
        app.state.session_factory = build_session_factory(engine)

    async def on_shutdown(_: Litestar) -> None:
        if engine is not None:
            await engine.dispose()

    api_v1 = Router(
        path="/api/v1",
        route_handlers=[
            HealthController,
            AuthController,
            TicketController,
            CommentController,
            UserController,
        ],
    )
    return TicketApp(
        route_handlers=[api_v1],
        dependencies={
            "db_session": Provide(provide_session),
            "settings": Provide(lambda: settings, sync_to_thread=False),
            "actor": Provide(provide_actor, sync_to_thread=False),
        },
        middleware=[
            build_rate_limit_middleware(settings),
            build_auth_middleware(settings),
        ],
        cors_config=(
            CORSConfig(allow_origins=settings.cors_origins, allow_credentials=True)
            if settings.cors_origins
            else None
        ),
        # No API docs in production.
        openapi_config=DEFAULT_OPENAPI_CONFIG if settings.environment != "production" else None,
        exception_handlers=EXCEPTION_HANDLERS,
        # Ticket schemas use camelCase aliases; serialise by alias.
        plugins=[PydanticPlugin(prefer_alias=True)],
        # With an injected factory the app needs no lifespan, so tests can drive it in-process.
        state=State({"session_factory": session_factory} if session_factory else {}),
        on_startup=[] if session_factory else [on_startup],
        on_shutdown=[] if session_factory else [on_shutdown],
        logging_config=None,
    )


app = create_app()
