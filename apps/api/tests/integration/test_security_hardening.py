import pytest
from litestar.testing import AsyncTestClient

from app.core.config import Settings
from app.main import create_app

_ORIGIN = "https://app.example.test"


def _settings(database_url: str, **overrides: object) -> Settings:
    values: dict[str, object] = {"database_url": database_url, **overrides}
    return Settings(**values)  # type: ignore[arg-type]  # test helper builds kwargs dynamically


async def test_api_responses_carry_security_headers(database_url: str) -> None:
    async with AsyncTestClient(app=create_app(_settings(database_url))) as client:
        response = await client.get("/api/v1/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


async def test_error_responses_carry_security_headers(database_url: str) -> None:
    async with AsyncTestClient(app=create_app(_settings(database_url))) as client:
        response = await client.get("/api/v1/nope")
    assert response.status_code == 404
    assert response.headers["x-content-type-options"] == "nosniff"


async def test_openapi_docs_are_available_in_development(database_url: str) -> None:
    async with AsyncTestClient(app=create_app(_settings(database_url))) as client:
        response = await client.get("/schema/openapi.json")
    assert response.status_code == 200
    assert "content-security-policy" not in response.headers


async def test_openapi_docs_are_disabled_in_production(database_url: str) -> None:
    prod = _settings(database_url, environment="production", secret_key="k" * 40)
    async with AsyncTestClient(app=create_app(prod)) as client:
        for path in ("/schema", "/schema/openapi.json", "/schema/swagger"):
            assert (await client.get(path)).status_code == 404


async def test_cors_allows_only_listed_origins(database_url: str) -> None:
    settings = _settings(database_url, cors_allowed_origins=_ORIGIN)
    async with AsyncTestClient(app=create_app(settings)) as client:
        allowed = await client.get("/api/v1/health", headers={"Origin": _ORIGIN})
        other = await client.get("/api/v1/health", headers={"Origin": "https://evil.test"})
    assert allowed.headers["access-control-allow-origin"] == _ORIGIN
    assert allowed.headers["access-control-allow-credentials"] == "true"
    assert "access-control-allow-origin" not in other.headers


async def test_no_cors_headers_when_no_origins_configured(database_url: str) -> None:
    async with AsyncTestClient(app=create_app(_settings(database_url))) as client:
        response = await client.get("/api/v1/health", headers={"Origin": _ORIGIN})
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("path", ["/api/v1/auth/login", "/api/v1/auth/register"])
async def test_auth_endpoints_are_rate_limited(database_url: str, path: str) -> None:
    settings = _settings(database_url, auth_rate_limit_per_minute=2)
    async with AsyncTestClient(app=create_app(settings)) as client:
        statuses = [(await client.post(path, json={})).status_code for _ in range(4)]
    assert statuses[2:] == [429, 429]
