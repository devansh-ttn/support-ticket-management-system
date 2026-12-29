import httpx
from litestar.testing import AsyncTestClient

from app.core.config import Settings
from app.main import app, create_app


async def test_health_returns_ok_envelope() -> None:
    async with AsyncTestClient(app=app) as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"status": "ok"}}


async def test_ready_returns_200_when_database_is_up(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"status": "ready"}}


async def test_ready_returns_503_when_database_is_down() -> None:
    # Nothing listens on port 1: a genuine connection failure, no mocks.
    dead = Settings(database_url="postgresql+asyncpg://nobody:nopass@127.0.0.1:1/none")
    async with AsyncTestClient(app=create_app(dead)) as client:
        response = await client.get("/api/v1/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "nobody" not in response.text  # no connection details leaked
