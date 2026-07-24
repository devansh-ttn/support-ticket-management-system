"""RBAC authorization policy integration tests."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.models import User


@pytest.mark.asyncio
async def test_regular_user_cannot_list_all_users(
    async_client: AsyncClient,
    regular_user: User,
    user_token_headers: dict[str, str],
    agent_token_headers: dict[str, str],
) -> None:
    denied = await async_client.get("/api/v1/users", headers=user_token_headers)
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Insufficient permissions"

    allowed = await async_client.get("/api/v1/users", headers=agent_token_headers)
    assert allowed.status_code == 200
    assert len(allowed.json()) >= 3


@pytest.mark.asyncio
async def test_regular_user_invalid_state_transition_returns_422(
    async_client: AsyncClient,
    sample_ticket: dict,
    regular_user: User,
    user_token_headers: dict[str, str],
) -> None:
    """Creator may attempt a transition; illegal OPEN→CLOSED yields 422."""
    assert sample_ticket["created_by_id"] == str(regular_user.id)
    response = await async_client.patch(
        f"/api/v1/tickets/{sample_ticket['id']}/status",
        headers=user_token_headers,
        json={"status": "CLOSED"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "INVALID_STATE_TRANSITION"
    assert "Invalid transition from OPEN to CLOSED" in body["detail"]


@pytest.mark.asyncio
async def test_regular_user_forbidden_on_foreign_ticket_status(
    async_client: AsyncClient,
    agent_user: User,
    regular_user: User,
    agent_token_headers: dict[str, str],
    user_token_headers: dict[str, str],
) -> None:
    """USER cannot change status on another author's ticket → 403."""
    created = await async_client.post(
        "/api/v1/tickets",
        headers=agent_token_headers,
        json={
            "title": "Agent-owned ticket",
            "description": "Regular user must not mutate status.",
            "priority": "MEDIUM",
        },
    )
    assert created.status_code == 201
    ticket_id = created.json()["id"]
    assert created.json()["created_by_id"] == str(agent_user.id)

    response = await async_client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=user_token_headers,
        json={"status": "IN_PROGRESS"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_agent_can_transition_open_to_in_progress(
    async_client: AsyncClient,
    sample_ticket: dict,
    agent_user: User,
    agent_token_headers: dict[str, str],
) -> None:
    response = await async_client.patch(
        f"/api/v1/tickets/{sample_ticket['id']}/status",
        headers=agent_token_headers,
        json={"status": "IN_PROGRESS"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "IN_PROGRESS"


@pytest.mark.asyncio
async def test_unauthenticated_list_tickets_returns_401(
    async_client: AsyncClient,
    seed_users: list[User],
) -> None:
    response = await async_client.get("/api/v1/tickets")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_unauthenticated_ticket_create_returns_401(
    async_client: AsyncClient,
    seed_users: list[User],
) -> None:
    response = await async_client.post(
        "/api/v1/tickets",
        json={"title": "x", "description": "y"},
    )
    assert response.status_code == 401
