"""Request id, access log and error-body traceability (phase 9, NFR-4)."""

import json
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.main import create_app
from app.models.user import Role
from tests.factories import auth_headers, make_user

HEALTH = "/api/v1/health"


@pytest.fixture
async def json_client(
    session_factory: async_sessionmaker[AsyncSession],
    database_url: str,
    capsys: pytest.CaptureFixture[str],
) -> Any:
    """Client whose app logs JSON to stdout (`capsys` is requested first so it is captured)."""
    app = create_app(
        Settings(database_url=database_url, log_format="json", log_level="INFO"),
        session_factory=session_factory,
    )
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as http:
        yield http


def _log_lines(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    out = capsys.readouterr().out
    return [json.loads(line) for line in out.splitlines() if line.startswith("{")]


async def test_request_id_is_generated_when_absent(client: httpx.AsyncClient) -> None:
    first = await client.get(HEALTH)
    second = await client.get(HEALTH)
    assert len(first.headers["x-request-id"]) == 32
    assert first.headers["x-request-id"] != second.headers["x-request-id"]


async def test_valid_inbound_request_id_is_echoed(client: httpx.AsyncClient) -> None:
    response = await client.get(HEALTH, headers={"X-Request-ID": "trace-123_abc.DEF"})
    assert response.headers["x-request-id"] == "trace-123_abc.DEF"


@pytest.mark.parametrize(
    "inbound",
    ["has space", "semi;colon", "x" * 65, "new\u00e9line", "<script>"],
)
async def test_malformed_inbound_request_id_is_replaced(
    client: httpx.AsyncClient, inbound: str
) -> None:
    response = await client.get(HEALTH, headers={"X-Request-ID": inbound.encode()})
    assert response.headers["x-request-id"] != inbound
    assert len(response.headers["x-request-id"]) == 32


async def test_error_body_carries_the_same_request_id(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/tickets", headers={"X-Request-ID": "abc-1"})
    assert response.status_code == 401
    assert response.headers["x-request-id"] == "abc-1"
    assert response.json()["error"]["requestId"] == "abc-1"


async def test_streamed_export_response_has_request_id(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user = make_user(role=Role.USER)
    db_session.add(user)
    await db_session.flush()
    response = await client.get(
        "/api/v1/tickets/export", headers={**auth_headers(user), "X-Request-ID": "stream-1"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["x-request-id"] == "stream-1"


async def test_access_log_has_request_fields(
    json_client: httpx.AsyncClient,
    capsys: pytest.CaptureFixture[str],
    db_session: AsyncSession,
) -> None:
    user = make_user(role=Role.USER)
    db_session.add(user)
    await db_session.flush()
    capsys.readouterr()
    await json_client.get(
        "/api/v1/tickets?page=1", headers={**auth_headers(user), "X-Request-ID": "log-1"}
    )
    lines = [line for line in _log_lines(capsys) if line.get("event") == "request"]
    assert len(lines) == 1
    line = lines[0]
    assert line["request_id"] == "log-1"
    assert line["method"] == "GET"
    assert line["path"] == "/api/v1/tickets"
    assert line["status"] == 200
    assert line["user_id"] == str(user.id)
    assert line["duration_ms"] >= 0


async def test_request_id_does_not_leak_between_requests(
    json_client: httpx.AsyncClient, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    await json_client.get(HEALTH, headers={"X-Request-ID": "first-1"})
    await json_client.get(HEALTH, headers={"X-Request-ID": "second-1"})
    ids = [line["request_id"] for line in _log_lines(capsys) if line.get("event") == "request"]
    assert ids == ["first-1", "second-1"]


async def test_unhandled_error_logs_traceback_with_id_but_not_in_body(
    json_client: httpx.AsyncClient,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def explode(*_: object, **__: object) -> bool:
        raise RuntimeError("kaboom-internal-detail")

    monkeypatch.setattr("app.services.health.HealthService.is_database_ready", explode)
    capsys.readouterr()
    response = await json_client.get("/api/v1/health/ready", headers={"X-Request-ID": "boom-1"})
    assert response.status_code == 500
    assert "kaboom-internal-detail" not in response.text
    assert "Traceback" not in response.text
    assert response.json()["error"]["requestId"] == "boom-1"

    errors = [line for line in _log_lines(capsys) if line.get("level") == "error"]
    assert errors, "the 500 must be logged server-side"
    assert errors[0]["request_id"] == "boom-1"
    assert "kaboom-internal-detail" in errors[0]["exception"]
    assert "Traceback" in errors[0]["exception"]
