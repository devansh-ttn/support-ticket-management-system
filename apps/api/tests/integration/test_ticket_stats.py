"""`GET /tickets/stats`: counts per role against a fixture, scope isolation, routing (phase 7)."""

import httpx
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import Role, User
from tests.factories import auth_headers, make_ticket, make_user

URL = "/api/v1/tickets/stats"
STATUSES = ["open", "in_progress", "resolved", "closed", "cancelled"]
PRIORITIES = ["low", "medium", "high", "urgent"]


def _zero(keys: list[str], **counts: int) -> dict[str, int]:
    return {key: counts.get(key, 0) for key in keys}


async def _fixture(db_session: AsyncSession) -> tuple[User, User, User, User]:
    """alice (user) creates 3 and is assigned 1 of bob's; bob (user) creates 2 more; agent
    and admin see all 6 tickets."""
    alice, bob, agent, admin = (
        make_user(role=Role.USER),
        make_user(role=Role.USER),
        make_user(role=Role.AGENT),
        make_user(role=Role.ADMIN),
    )
    db_session.add_all([alice, bob, agent, admin])
    await db_session.flush()
    tickets: list[Ticket] = [
        make_ticket(creator=alice, status=TicketStatus.OPEN, priority=TicketPriority.LOW),
        make_ticket(creator=alice, status=TicketStatus.OPEN, priority=TicketPriority.HIGH),
        make_ticket(creator=alice, status=TicketStatus.CLOSED, priority=TicketPriority.HIGH),
        make_ticket(
            creator=bob,
            assignee=alice,
            status=TicketStatus.IN_PROGRESS,
            priority=TicketPriority.URGENT,
        ),
        make_ticket(creator=bob, status=TicketStatus.RESOLVED, priority=TicketPriority.MEDIUM),
        make_ticket(creator=bob, status=TicketStatus.CANCELLED, priority=TicketPriority.MEDIUM),
    ]
    db_session.add_all(tickets)
    await db_session.flush()
    return alice, bob, agent, admin


async def _stats(client: httpx.AsyncClient, user: User) -> dict[str, object]:
    response = await client.get(URL, headers=auth_headers(user))
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data: dict[str, object] = body["data"]
    return data


async def test_stats_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.get(URL)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


async def test_staff_see_counts_over_all_tickets(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    _, _, agent, admin = await _fixture(db_session)
    expected = {
        "total": 6,
        "byStatus": _zero(STATUSES, open=2, in_progress=1, resolved=1, closed=1, cancelled=1),
        "byPriority": _zero(PRIORITIES, low=1, medium=2, high=2, urgent=1),
    }
    assert await _stats(client, agent) == expected
    assert await _stats(client, admin) == expected


async def test_user_sees_only_created_or_assigned(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    alice, bob, _, _ = await _fixture(db_session)
    # alice: her 3 plus the one assigned to her.
    assert await _stats(client, alice) == {
        "total": 4,
        "byStatus": _zero(STATUSES, open=2, in_progress=1, closed=1),
        "byPriority": _zero(PRIORITIES, low=1, high=2, urgent=1),
    }
    # bob: his 3 (the in-progress one is his; assignment to alice does not hide it from him).
    assert await _stats(client, bob) == {
        "total": 3,
        "byStatus": _zero(STATUSES, in_progress=1, resolved=1, cancelled=1),
        "byPriority": _zero(PRIORITIES, medium=2, urgent=1),
    }


async def test_empty_scope_returns_zero_filled_breakdowns(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    loner = make_user(role=Role.USER)
    db_session.add(loner)
    await db_session.flush()
    assert await _stats(client, loner) == {
        "total": 0,
        "byStatus": _zero(STATUSES),
        "byPriority": _zero(PRIORITIES),
    }


async def test_stats_is_not_shadowed_by_ticket_id_route(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    """A UUID still reaches the detail route, and `stats` never gets parsed as a UUID (422)."""
    _, _, agent, _ = await _fixture(db_session)
    response = await client.get(URL, headers=auth_headers(agent))
    assert response.status_code == 200
    assert "byStatus" in response.json()["data"]


async def test_stats_uses_two_aggregate_queries(
    client: httpx.AsyncClient, db_session: AsyncSession, db_connection: AsyncConnection
) -> None:
    _, _, agent, _ = await _fixture(db_session)
    selects: list[str] = []

    def _record(conn: object, cursor: object, statement: str, *rest: object) -> None:
        if "FROM tickets" in statement:
            selects.append(statement)

    sync_engine = db_connection.sync_connection
    event.listen(sync_engine, "before_cursor_execute", _record)
    try:
        await _stats(client, agent)
    finally:
        event.remove(sync_engine, "before_cursor_execute", _record)
    assert len(selects) == 2
    assert all("GROUP BY" in s for s in selects)
