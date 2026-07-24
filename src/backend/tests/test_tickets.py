"""CRUD, validation, filter, and CSV export API tests."""

from __future__ import annotations

import csv
import io

import pytest
from httpx import AsyncClient

from app.models import User


@pytest.mark.asyncio
async def test_create_ticket_missing_fields_returns_422(
    async_client: AsyncClient,
    seed_users: list[User],
    auth_headers: dict[str, dict[str, str]],
) -> None:
    response = await async_client.post(
        "/api/v1/tickets",
        headers=auth_headers["user"],
        json={},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"]


@pytest.mark.asyncio
async def test_create_ticket_persists_and_lists(
    async_client: AsyncClient,
    seed_users: list[User],
    auth_headers: dict[str, dict[str, str]],
) -> None:
    create = await async_client.post(
        "/api/v1/tickets",
        headers=auth_headers["admin"],
        json={
            "title": "Persist me",
            "description": "Ensure DB write is visible via list.",
            "priority": "LOW",
        },
    )
    assert create.status_code == 201
    ticket_id = create.json()["id"]
    assert create.json()["created_by_id"] == str(seed_users[0].id)

    detail = await async_client.get(
        f"/api/v1/tickets/{ticket_id}",
        headers=auth_headers["admin"],
    )
    assert detail.status_code == 200
    assert detail.json()["title"] == "Persist me"
    assert detail.json()["status"] == "OPEN"

    listing = await async_client.get("/api/v1/tickets", headers=auth_headers["admin"])
    assert listing.status_code == 200
    ids = {item["id"] for item in listing.json()["items"]}
    assert ticket_id in ids


@pytest.mark.asyncio
async def test_filter_tickets_by_priority_and_search(
    async_client: AsyncClient,
    seed_users: list[User],
    auth_headers: dict[str, dict[str, str]],
) -> None:
    payloads = [
        {
            "title": "Password reset failure",
            "description": "SSO password flow broken",
            "priority": "HIGH",
        },
        {
            "title": "Widget layout",
            "description": "Unrelated UI polish",
            "priority": "LOW",
        },
        {
            "title": "Urgent password lockout",
            "description": "Users cannot unlock after password attempt",
            "priority": "URGENT",
        },
    ]
    for payload in payloads:
        assert (
            await async_client.post(
                "/api/v1/tickets",
                headers=auth_headers["user"],
                json=payload,
            )
        ).status_code == 201

    by_priority = await async_client.get(
        "/api/v1/tickets",
        headers=auth_headers["agent"],
        params={"priority": "HIGH"},
    )
    assert by_priority.status_code == 200
    high_items = by_priority.json()["items"]
    assert high_items
    assert all(item["priority"] == "HIGH" for item in high_items)

    by_search = await async_client.get(
        "/api/v1/tickets",
        headers=auth_headers["agent"],
        params={"search": "password", "priority": "URGENT"},
    )
    assert by_search.status_code == 200
    search_items = by_search.json()["items"]
    assert len(search_items) == 1
    assert "password" in search_items[0]["title"].lower()
    assert search_items[0]["priority"] == "URGENT"


@pytest.mark.asyncio
async def test_csv_export_formatting_and_contents(
    async_client: AsyncClient,
    seed_users: list[User],
    auth_headers: dict[str, dict[str, str]],
) -> None:
    own = await async_client.post(
        "/api/v1/tickets",
        headers=auth_headers["admin"],
        json={
            "title": "Owner ticket",
            "description": "Should appear in CSV export",
            "priority": "MEDIUM",
            "assigned_to_id": str(seed_users[1].id),
        },
    )
    assert own.status_code == 201
    own_id = own.json()["id"]

    foreign = await async_client.post(
        "/api/v1/tickets",
        headers=auth_headers["user"],
        json={
            "title": "Other user ticket",
            "description": "Must not appear in owner export",
            "priority": "LOW",
        },
    )
    assert foreign.status_code == 201

    response = await async_client.get(
        "/api/v1/tickets/export/csv",
        headers=auth_headers["admin"],
    )
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "tickets-export.csv" in response.headers.get("content-disposition", "")

    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert rows
    assert {row["id"] for row in rows} == {own_id}
    exported = rows[0]
    assert exported["title"] == "Owner ticket"
    assert exported["description"] == "Should appear in CSV export"
    assert exported["priority"] == "MEDIUM"
    assert exported["status"] == "OPEN"
    assert exported["created_by_id"] == str(seed_users[0].id)
    assert exported["assigned_to_id"] == str(seed_users[1].id)
    assert exported["created_at"]
    assert exported["updated_at"]


@pytest.mark.asyncio
async def test_comment_create_and_list(
    async_client: AsyncClient,
    sample_ticket: dict,
    seed_users: list[User],
    auth_headers: dict[str, dict[str, str]],
) -> None:
    ticket_id = sample_ticket["id"]

    create = await async_client.post(
        f"/api/v1/tickets/{ticket_id}/comments",
        headers=auth_headers["user"],
        json={"message": "First note"},
    )
    assert create.status_code == 201
    assert create.json()["message"] == "First note"
    assert create.json()["created_by_id"] == str(seed_users[2].id)

    listed = await async_client.get(
        f"/api/v1/tickets/{ticket_id}/comments",
        headers=auth_headers["user"],
    )
    assert listed.status_code == 200
    messages = [item["message"] for item in listed.json()]
    assert messages == ["First note"]

    blank = await async_client.post(
        f"/api/v1/tickets/{ticket_id}/comments",
        headers=auth_headers["user"],
        json={"message": "   "},
    )
    assert blank.status_code == 422
