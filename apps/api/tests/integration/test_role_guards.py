from collections.abc import AsyncGenerator
from datetime import timedelta

import httpx
import pytest
from litestar import Litestar, get
from litestar.datastructures import State
from litestar.di import NamedDependency, Provide
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.actor import Actor
from app.core.auth import build_auth_middleware, provide_actor, require_roles
from app.core.config import Settings
from app.core.errors import EXCEPTION_HANDLERS
from app.core.security import create_access_token
from app.models.user import Role
from tests.factories import TEST_SECRET_KEY, make_user


@get("/who", sync_to_thread=False)
def who(actor: NamedDependency[Actor]) -> dict[str, str]:
    return {"role": actor.role.value}


@get("/staff", guards=[require_roles(Role.AGENT, Role.ADMIN)], sync_to_thread=False)
def staff_only() -> dict[str, str]:
    return {"ok": "staff"}


@get("/admin", guards=[require_roles(Role.ADMIN)], sync_to_thread=False)
def admin_only() -> dict[str, str]:
    return {"ok": "admin"}


@pytest.fixture
async def guarded_client(
    session_factory: async_sessionmaker[AsyncSession], database_url: str
) -> AsyncGenerator[httpx.AsyncClient]:
    settings = Settings(database_url=database_url)
    app = Litestar(
        route_handlers=[who, staff_only, admin_only],
        dependencies={"actor": Provide(provide_actor, sync_to_thread=False)},
        middleware=[build_auth_middleware(settings)],
        exception_handlers=EXCEPTION_HANDLERS,
        state=State({"session_factory": session_factory}),
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as http:
        yield http


async def _bearer(db_session: AsyncSession, role: Role) -> dict[str, str]:
    user = make_user(role=role)
    db_session.add(user)
    await db_session.commit()
    token = create_access_token(
        user_id=user.id,
        role=role,
        secret=TEST_SECRET_KEY,
        ttl=timedelta(minutes=5),
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    ("path", "allowed"),
    [
        ("/who", {Role.USER, Role.AGENT, Role.ADMIN}),
        ("/staff", {Role.AGENT, Role.ADMIN}),
        ("/admin", {Role.ADMIN}),
    ],
)
@pytest.mark.parametrize("role", list(Role))
async def test_guard_matrix(
    guarded_client: httpx.AsyncClient,
    db_session: AsyncSession,
    path: str,
    allowed: set[Role],
    role: Role,
) -> None:
    response = await guarded_client.get(path, headers=await _bearer(db_session, role))
    if role in allowed:
        assert response.status_code == 200
    else:
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize("path", ["/who", "/staff", "/admin"])
async def test_protected_routes_require_authentication(
    guarded_client: httpx.AsyncClient, path: str
) -> None:
    response = await guarded_client.get(path)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"
