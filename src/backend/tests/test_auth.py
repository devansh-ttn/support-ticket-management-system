"""Integration tests for login, JWT validation, and /auth/me."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.models import User


@pytest.mark.asyncio
async def test_login_valid_credentials_returns_access_token(
    async_client: AsyncClient,
    admin_user: User,
) -> None:
    response = await async_client.post(
        "/api/v1/auth/login",
        data={"username": "admin@example.com", "password": "AdminPass123!"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)
    assert len(body["access_token"]) > 20


@pytest.mark.asyncio
async def test_login_json_valid_credentials_returns_access_token(
    async_client: AsyncClient,
    regular_user: User,
) -> None:
    response = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "UserPass123!"},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_password_returns_401(
    async_client: AsyncClient,
    admin_user: User,
) -> None:
    response = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "not-the-password"},
    )
    assert response.status_code == 401
    assert "Incorrect email or password" in response.json()["detail"]


@pytest.mark.asyncio
async def test_auth_me_with_valid_token(
    async_client: AsyncClient,
    admin_user: User,
    admin_token_headers: dict[str, str],
) -> None:
    response = await async_client.get("/api/v1/auth/me", headers=admin_token_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(admin_user.id)
    assert body["email"] == "admin@example.com"
    assert body["role"] == "ADMIN"
    assert "hashed_password" not in body


@pytest.mark.asyncio
async def test_auth_me_missing_token_returns_401(
    async_client: AsyncClient,
    admin_user: User,
) -> None:
    response = await async_client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_auth_me_invalid_token_returns_401(
    async_client: AsyncClient,
    admin_user: User,
) -> None:
    response = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_then_me_round_trip(
    async_client: AsyncClient,
    agent_user: User,
) -> None:
    login = await async_client.post(
        "/api/v1/auth/login",
        data={"username": "agent@example.com", "password": "AgentPass123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == str(agent_user.id)
    assert me.json()["role"] == "AGENT"


@pytest.mark.asyncio
async def test_admin_creates_user(
    async_client: AsyncClient,
    admin_token_headers: dict[str, str],
    agent_token_headers: dict[str, str],
) -> None:
    response = await async_client.post(
        "/api/v1/users",
        headers=admin_token_headers,
        json={
            "name": "New Agent",
            "email": "new.agent@example.com",
            "password": "NewAgentPass1!",
            "role": "AGENT",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new.agent@example.com"
    assert body["role"] == "AGENT"
    assert "hashed_password" not in body

    forbidden = await async_client.post(
        "/api/v1/users",
        headers=agent_token_headers,
        json={
            "name": "Nope",
            "email": "nope@example.com",
            "password": "NopePass123!",
            "role": "USER",
        },
    )
    assert forbidden.status_code == 403
