"""Integration tests for ticket status state-machine transitions."""

from __future__ import annotations

import pytest
from httpx import AsyncClient, Response


async def _set_status(
    client: AsyncClient,
    ticket_id: str,
    status: str,
    headers: dict[str, str],
) -> Response:
    return await client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=headers,
        json={"status": status},
    )


@pytest.mark.asyncio
async def test_open_to_in_progress_succeeds(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    response = await _set_status(
        async_client,
        sample_ticket["id"],
        "IN_PROGRESS",
        auth_headers["agent"],
    )
    assert response.status_code == 200
    assert response.json()["status"] == "IN_PROGRESS"


@pytest.mark.asyncio
async def test_in_progress_to_resolved_succeeds(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    headers = auth_headers["agent"]
    assert (
        await _set_status(async_client, sample_ticket["id"], "IN_PROGRESS", headers)
    ).status_code == 200
    response = await _set_status(
        async_client,
        sample_ticket["id"],
        "RESOLVED",
        headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "RESOLVED"


@pytest.mark.asyncio
async def test_resolved_to_closed_succeeds(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    ticket_id = sample_ticket["id"]
    headers = auth_headers["agent"]
    assert (await _set_status(async_client, ticket_id, "IN_PROGRESS", headers)).status_code == 200
    assert (await _set_status(async_client, ticket_id, "RESOLVED", headers)).status_code == 200
    response = await _set_status(async_client, ticket_id, "CLOSED", headers)
    assert response.status_code == 200
    assert response.json()["status"] == "CLOSED"


@pytest.mark.asyncio
async def test_open_to_cancelled_succeeds(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    response = await _set_status(
        async_client,
        sample_ticket["id"],
        "CANCELLED",
        auth_headers["user"],
    )
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


@pytest.mark.asyncio
async def test_in_progress_to_cancelled_succeeds(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    headers = auth_headers["agent"]
    assert (
        await _set_status(async_client, sample_ticket["id"], "IN_PROGRESS", headers)
    ).status_code == 200
    response = await _set_status(async_client, sample_ticket["id"], "CANCELLED", headers)
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


@pytest.mark.asyncio
async def test_open_to_closed_returns_422(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    response = await _set_status(
        async_client,
        sample_ticket["id"],
        "CLOSED",
        auth_headers["agent"],
    )
    assert response.status_code == 422
    body = response.json()
    assert "Invalid transition from OPEN to CLOSED" in body["detail"]
    assert body["code"] == "INVALID_STATE_TRANSITION"
    assert body["errors"][0]["from"] == "OPEN"
    assert body["errors"][0]["to"] == "CLOSED"
    assert "IN_PROGRESS" in body["errors"][0]["allowed"]


@pytest.mark.asyncio
async def test_resolved_to_in_progress_returns_422(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    ticket_id = sample_ticket["id"]
    headers = auth_headers["agent"]
    assert (await _set_status(async_client, ticket_id, "IN_PROGRESS", headers)).status_code == 200
    assert (await _set_status(async_client, ticket_id, "RESOLVED", headers)).status_code == 200
    response = await _set_status(async_client, ticket_id, "IN_PROGRESS", headers)
    assert response.status_code == 422
    assert "Invalid transition from RESOLVED to IN_PROGRESS" in response.json()["detail"]


@pytest.mark.asyncio
async def test_closed_to_open_returns_422(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    ticket_id = sample_ticket["id"]
    headers = auth_headers["agent"]
    assert (await _set_status(async_client, ticket_id, "IN_PROGRESS", headers)).status_code == 200
    assert (await _set_status(async_client, ticket_id, "RESOLVED", headers)).status_code == 200
    assert (await _set_status(async_client, ticket_id, "CLOSED", headers)).status_code == 200
    response = await _set_status(async_client, ticket_id, "OPEN", headers)
    assert response.status_code == 422
    assert "Invalid transition from CLOSED to OPEN" in response.json()["detail"]


@pytest.mark.asyncio
async def test_cancelled_to_in_progress_returns_422(
    async_client: AsyncClient,
    sample_ticket: dict,
    auth_headers: dict[str, dict[str, str]],
) -> None:
    ticket_id = sample_ticket["id"]
    headers = auth_headers["agent"]
    assert (await _set_status(async_client, ticket_id, "CANCELLED", headers)).status_code == 200
    response = await _set_status(async_client, ticket_id, "IN_PROGRESS", headers)
    assert response.status_code == 422
    assert "Invalid transition from CANCELLED to IN_PROGRESS" in response.json()["detail"]
