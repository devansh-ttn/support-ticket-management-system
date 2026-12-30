"""Error-envelope contract over every registered route (phase 9, NFR-2, NFR-4, FR-32).

`CASES` is hand-written and must list exactly the routes the app registers, so adding a route
without deciding how its errors look fails `test_cases_cover_every_registered_route`.
"""

from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass
from typing import Any

import httpx
import pytest
from litestar.routes import HTTPRoute
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.main import create_app
from app.models.user import Role
from tests.factories import auth_headers, make_ticket, make_user

SQL_AND_TRACE_MARKERS = ("Traceback", "SELECT ", "INSERT ", "sqlalchemy", "asyncpg", "boom-secret")
MISSING_ID = "00000000-0000-4000-8000-000000000000"
PREFIX = "/api/v1"


@dataclass(frozen=True)
class Case:
    public: bool = False
    # A body that passes validation, used for 404 and forced-500 requests.
    body: dict[str, Any] | None = None
    # How to trigger a 422. Routes with a `{ticket_id}` use a malformed id automatically.
    bad_body: dict[str, Any] | None = None
    bad_query: str | None = None
    # Whether a signed-in `user` is rejected with 403 on their own ticket.
    forbidden_for_user: bool = False


NEW_TICKET = {"title": "Printer on fire", "description": "It is smoking badly", "priority": "high"}
CASES: dict[tuple[str, str], Case] = {
    ("GET", "/health"): Case(public=True),
    ("GET", "/health/ready"): Case(public=True),
    ("POST", "/auth/login"): Case(
        public=True, body={"email": "nobody@example.test", "password": "Passw0rdOK"}, bad_body={}
    ),
    ("POST", "/auth/register"): Case(
        public=True,
        body={"email": "new@example.test", "password": "Passw0rdOK", "name": "New Person"},
        bad_body={},
    ),
    ("POST", "/auth/refresh"): Case(public=True),
    ("POST", "/auth/logout"): Case(public=True),
    ("GET", "/auth/me"): Case(),
    ("GET", "/users/team"): Case(),
    ("GET", "/tickets"): Case(bad_query="page=0"),
    ("POST", "/tickets"): Case(body=NEW_TICKET, bad_body={"title": ""}),
    ("GET", "/tickets/stats"): Case(),
    ("GET", "/tickets/export"): Case(bad_query="status=bogus"),
    ("GET", "/tickets/{ticket_id}"): Case(),
    ("PATCH", "/tickets/{ticket_id}"): Case(
        body={"title": "A fresh title"}, bad_body={"title": ""}
    ),
    ("DELETE", "/tickets/{ticket_id}"): Case(forbidden_for_user=True),
    ("PATCH", "/tickets/{ticket_id}/status"): Case(
        body={"status": "in_progress"}, bad_body={"status": "bogus"}, forbidden_for_user=True
    ),
    ("PUT", "/tickets/{ticket_id}/assignee"): Case(
        body={"assignedToId": MISSING_ID},
        bad_body={"assignedToId": "nope"},
        forbidden_for_user=True,
    ),
    ("GET", "/tickets/{ticket_id}/comments"): Case(),
    ("POST", "/tickets/{ticket_id}/comments"): Case(body={"body": "A comment"}, bad_body={}),
}


def _routes(keep: Callable[[str, str, Case], bool]) -> Any:
    chosen = [(m, p) for (m, p), case in CASES.items() if keep(m, p, case)]
    return pytest.mark.parametrize(("method", "path"), chosen, ids=[f"{m} {p}" for m, p in chosen])


def _registered_routes() -> set[tuple[str, str]]:
    routes: set[tuple[str, str]] = set()
    for route in create_app().routes:
        if not isinstance(route, HTTPRoute) or not route.path.startswith(PREFIX):
            continue
        path = route.path.removeprefix(PREFIX).replace("{ticket_id:str}", "{ticket_id}")
        for handler in route.route_handlers:
            routes |= {(m, path or "/") for m in handler.http_methods if m != "OPTIONS"}
    return routes


def _url(path: str, ticket_id: str = MISSING_ID) -> str:
    return PREFIX + path.replace("{ticket_id}", ticket_id)


def assert_envelope(response: httpx.Response, status: int, code: str | None = None) -> None:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["success"] is False
    error = body["error"]
    assert set(error) >= {"code", "message", "details", "requestId"}
    assert error["requestId"] == response.headers["x-request-id"]
    if code:
        assert error["code"] == code
    for marker in SQL_AND_TRACE_MARKERS:
        assert marker not in response.text


@pytest.fixture
async def people(db_session: AsyncSession) -> dict[str, Any]:
    owner, admin = make_user(role=Role.USER), make_user(role=Role.ADMIN)
    db_session.add_all([owner, admin])
    await db_session.flush()
    ticket = make_ticket(creator=owner)
    db_session.add(ticket)
    await db_session.flush()
    return {
        "owner": auth_headers(owner),
        "admin": auth_headers(admin),
        "ticket_id": str(ticket.id),
    }


def test_cases_cover_every_registered_route() -> None:
    assert set(CASES) == _registered_routes()


@_routes(lambda m, p, c: not c.public)
async def test_missing_token_is_401_envelope(
    client: httpx.AsyncClient, method: str, path: str
) -> None:
    assert_envelope(await client.request(method, _url(path)), 401, "UNAUTHENTICATED")


@_routes(lambda m, p, c: c.forbidden_for_user)
async def test_forbidden_is_403_envelope(
    client: httpx.AsyncClient, people: dict[str, Any], method: str, path: str
) -> None:
    case = CASES[method, path]
    response = await client.request(
        method, _url(path, people["ticket_id"]), headers=people["owner"], json=case.body
    )
    assert_envelope(response, 403, "FORBIDDEN")


@_routes(lambda m, p, c: "{ticket_id}" in p)
async def test_missing_resource_is_404_envelope(
    client: httpx.AsyncClient, people: dict[str, Any], method: str, path: str
) -> None:
    case = CASES[method, path]
    response = await client.request(method, _url(path), headers=people["admin"], json=case.body)
    assert_envelope(response, 404, "NOT_FOUND")


@_routes(lambda m, p, c: "{ticket_id}" in p or c.bad_body is not None or c.bad_query is not None)
async def test_invalid_input_is_422_envelope_with_field_details(
    client: httpx.AsyncClient, people: dict[str, Any], method: str, path: str
) -> None:
    case = CASES[method, path]
    headers = None if case.public else people["admin"]
    if "{ticket_id}" in path:
        response = await client.request(
            method, _url(path, "not-a-uuid"), headers=headers, json=case.body
        )
    elif case.bad_body is not None:
        response = await client.request(method, _url(path), headers=headers, json=case.bad_body)
    else:
        assert case.bad_query is not None
        response = await client.request(method, f"{_url(path)}?{case.bad_query}", headers=headers)
    assert_envelope(response, 422, "VALIDATION_ERROR")
    details = response.json()["error"]["details"]
    assert isinstance(details, list)
    for item in details:
        assert set(item) == {"field", "message", "type"}


@pytest.fixture
async def broken_db_client(
    session_factory: async_sessionmaker[AsyncSession],
    database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncGenerator[httpx.AsyncClient]:
    async def exploding_session() -> AsyncGenerator[AsyncSession]:
        raise RuntimeError("boom-secret: SELECT password_hash FROM users")
        yield  # pragma: no cover - makes this an async generator like the real provider

    monkeypatch.setattr("app.main.provide_session", exploding_session)
    app = create_app(Settings(database_url=database_url), session_factory=session_factory)
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as http:
        yield http


@_routes(lambda m, p, c: (m, p) != ("GET", "/health"))
async def test_unexpected_failure_is_generic_500_envelope(
    broken_db_client: httpx.AsyncClient,
    people: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    path: str,
) -> None:
    if (method, path) == ("GET", "/tickets/export"):
        # The export streams from its own session, so inject the fault at the service call.
        async def exploding_export(*_: object, **__: object) -> AsyncGenerator[str]:
            raise RuntimeError("boom-secret: SELECT password_hash FROM users")
            yield ""  # pragma: no cover - makes this an async generator

        monkeypatch.setattr("app.services.ticket.TicketService.export_csv", exploding_export)
    case = CASES[method, path]
    headers = None if case.public else people["admin"]
    response = await broken_db_client.request(
        method, _url(path, people["ticket_id"]), headers=headers, json=case.body
    )
    assert_envelope(response, 500, "INTERNAL_ERROR")
    assert response.json()["error"]["message"] == "Unexpected error"


async def test_unknown_route_is_404_envelope(client: httpx.AsyncClient) -> None:
    assert_envelope(await client.get(f"{PREFIX}/does-not-exist"), 404, "NOT_FOUND")


async def test_wrong_method_is_405_envelope(client: httpx.AsyncClient) -> None:
    response = await client.delete(f"{PREFIX}/health")
    assert_envelope(response, 405, "METHOD_NOT_ALLOWED")


async def test_malformed_json_is_enveloped_client_error(
    client: httpx.AsyncClient, people: dict[str, Any]
) -> None:
    response = await client.post(
        f"{PREFIX}/tickets",
        headers={**people["admin"], "Content-Type": "application/json"},
        content=b"{not json",
    )
    assert response.status_code in (400, 422)
    assert_envelope(response, response.status_code)


async def test_rate_limited_is_429_envelope(
    session_factory: async_sessionmaker[AsyncSession], database_url: str
) -> None:
    settings = Settings(database_url=database_url, auth_rate_limit_per_minute=1)
    app = create_app(settings, session_factory=session_factory)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as http:
        body = {"email": "nobody@example.test", "password": "Passw0rdOK"}
        await http.post(f"{PREFIX}/auth/login", json=body)
        response = await http.post(f"{PREFIX}/auth/login", json=body)
    assert_envelope(response, 429, "RATE_LIMITED")
