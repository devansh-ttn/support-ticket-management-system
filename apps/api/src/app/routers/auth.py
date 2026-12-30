from typing import Annotated, Any

from litestar import Controller, Request, Response, get, post
from litestar.datastructures import Cookie
from litestar.di import NamedDependency
from litestar.params import Body
from litestar.status_codes import HTTP_200_OK, HTTP_201_CREATED
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.config import Settings
from app.core.errors import ForbiddenError
from app.routers.responses import error_responses
from app.schemas.auth import LoginRequest, MessageOut, RegisterRequest, TokenOut, UserOut
from app.schemas.common import Envelope
from app.services.auth import AuthService, ClientInfo, IssuedTokens

REFRESH_COOKIE = "refresh_token"
AUTH_PATH = "/api/v1/auth"
CSRF_HEADER = "X-Requested-With"


def _client_info(request: Request[Any, Any, Any]) -> ClientInfo:
    return ClientInfo(
        user_agent=request.headers.get("User-Agent"),
        ip=request.client.host if request.client else None,
    )


def _require_csrf_header(request: Request[Any, Any, Any]) -> None:
    """Cookie-authenticated routes need a header a cross-site form post cannot set."""
    if not request.headers.get(CSRF_HEADER):
        raise ForbiddenError(f"Missing {CSRF_HEADER} header")


def _refresh_cookie(settings: Settings, value: str, *, max_age: int) -> Cookie:
    return Cookie(
        key=REFRESH_COOKIE,
        value=value,
        max_age=max_age,
        path=AUTH_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


def _token_response(settings: Settings, issued: IssuedTokens) -> Response[Envelope[TokenOut]]:
    body = Envelope(
        data=TokenOut(
            access_token=issued.access_token,
            expires_in=issued.expires_in,
            user=UserOut.from_user(issued.user),
        )
    )
    max_age = settings.refresh_ttl_days * 24 * 3600
    return Response(
        body,
        status_code=HTTP_200_OK,
        cookies=[_refresh_cookie(settings, issued.refresh_token, max_age=max_age)],
        headers={"Cache-Control": "no-store"},
    )


class AuthController(Controller):
    path = "/auth"
    tags = ["Auth"]

    @post(
        "/register",
        summary="Register a New User-Role Account",
        responses=error_responses(409, 422, 429),
    )
    async def register(
        self,
        data: Annotated[RegisterRequest, Body()],
        db_session: NamedDependency[AsyncSession],
        settings: NamedDependency[Settings],
    ) -> Response[Envelope[UserOut]]:
        user = await AuthService(db_session, settings).register(
            name=data.name, email=data.email, password=data.password
        )
        return Response(Envelope(data=UserOut.from_user(user)), status_code=HTTP_201_CREATED)

    @post(
        "/login",
        status_code=HTTP_200_OK,
        summary="Log In and Receive an Access Token Plus Refresh Cookie",
        responses=error_responses(401, 422, 429),
    )
    async def login(
        self,
        request: Request[Any, Any, Any],
        data: Annotated[LoginRequest, Body()],
        db_session: NamedDependency[AsyncSession],
        settings: NamedDependency[Settings],
    ) -> Response[Envelope[TokenOut]]:
        issued = await AuthService(db_session, settings).login(
            email=data.email, password=data.password, client=_client_info(request)
        )
        return _token_response(settings, issued)

    @post(
        "/refresh",
        status_code=HTTP_200_OK,
        summary="Rotate the Refresh Token and Issue a New Access Token",
        responses=error_responses(401, 403, 429),
    )
    async def refresh(
        self,
        request: Request[Any, Any, Any],
        db_session: NamedDependency[AsyncSession],
        settings: NamedDependency[Settings],
    ) -> Response[Envelope[TokenOut]]:
        _require_csrf_header(request)
        issued = await AuthService(db_session, settings).refresh(
            request.cookies.get(REFRESH_COOKIE), _client_info(request)
        )
        return _token_response(settings, issued)

    @post(
        "/logout",
        status_code=HTTP_200_OK,
        summary="Invalidate the Session Server-Side and Clear the Cookie",
        responses=error_responses(403, 429),
    )
    async def logout(
        self,
        request: Request[Any, Any, Any],
        db_session: NamedDependency[AsyncSession],
        settings: NamedDependency[Settings],
    ) -> Response[Envelope[MessageOut]]:
        _require_csrf_header(request)
        await AuthService(db_session, settings).logout(request.cookies.get(REFRESH_COOKIE))
        return Response(
            Envelope(data=MessageOut(message="Logged out")),
            status_code=HTTP_200_OK,
            cookies=[_refresh_cookie(settings, "", max_age=0)],
        )

    @get("/me", summary="Current User Profile", responses=error_responses(401))
    async def me(
        self,
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
        settings: NamedDependency[Settings],
    ) -> Envelope[UserOut]:
        user = await AuthService(db_session, settings).me(actor)
        return Envelope(data=UserOut.from_user(user))
