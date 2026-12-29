from litestar.testing import AsyncTestClient

from app.main import app


async def test_health_returns_ok_envelope() -> None:
    async with AsyncTestClient(app=app) as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"status": "ok"}}
