from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import Role, User
from tests.factories import auth_headers, make_ticket, make_user

URL = "/api/v1/tickets"
T0 = datetime(2026, 1, 1, tzinfo=UTC)


async def _users(db_session: AsyncSession, *roles: Role) -> list[User]:
    users = [make_user(role=role) for role in roles]
    db_session.add_all(users)
    await db_session.flush()
    return users


async def _tickets(
    db_session: AsyncSession, creator: User, count: int, **kwargs: object
) -> list[Ticket]:
    """`count` tickets, oldest first, one minute apart (now() is constant in a test transaction)."""
    tickets = []
    for i in range(count):
        ticket = make_ticket(creator=creator, **kwargs)  # type: ignore[arg-type]  # forwarded
        ticket.created_at = T0 + timedelta(minutes=i)
        tickets.append(ticket)
    db_session.add_all(tickets)
    await db_session.flush()
    return tickets


async def _list(
    client: httpx.AsyncClient, user: User, params: dict[str, object] | None = None
) -> httpx.Response:
    return await client.get(URL, params=params, headers=auth_headers(user))  # type: ignore[arg-type]


def _ids(response: httpx.Response) -> list[str]:
    return [item["id"] for item in response.json()["data"]]


# --- auth and validation ----------------------------------------------------------------------


async def test_list_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.get(URL)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"page": "abc"},
        {"pageSize": 0},
        {"pageSize": -5},
        {"pageSize": "many"},
        {"status": "bogus"},
        {"status": "open,bogus"},
        {"priority": "critical"},
        {"search": "x" * 101},
    ],
)
async def test_invalid_params_return_422_with_field_details(
    client: httpx.AsyncClient, db_session: AsyncSession, params: dict[str, object]
) -> None:
    (user,) = await _users(db_session, Role.USER)
    response = await _list(client, user, params)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]
    assert all({"field", "message"} <= d.keys() for d in error["details"])


# --- pagination -------------------------------------------------------------------------------


async def test_empty_result_returns_empty_list_and_correct_meta(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    response = await _list(client, user)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"] == []
    assert body["meta"] == {"page": 1, "pageSize": 50, "total": 0, "totalPages": 0}


async def test_pagination_first_last_and_beyond_last(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    tickets = await _tickets(db_session, user, 5)
    newest_first = [str(t.id) for t in reversed(tickets)]

    first = await _list(client, user, {"page": 1, "pageSize": 2})
    assert _ids(first) == newest_first[:2]
    assert first.json()["meta"] == {"page": 1, "pageSize": 2, "total": 5, "totalPages": 3}

    last = await _list(client, user, {"page": 3, "pageSize": 2})
    assert _ids(last) == newest_first[4:]

    beyond = await _list(client, user, {"page": 4, "pageSize": 2})
    assert beyond.status_code == 200
    assert beyond.json()["data"] == []
    assert beyond.json()["meta"] == {"page": 4, "pageSize": 2, "total": 5, "totalPages": 3}


async def test_page_size_above_100_is_capped_not_rejected(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    await _tickets(db_session, user, 3)
    response = await _list(client, user, {"pageSize": 500})
    assert response.status_code == 200
    assert response.json()["meta"]["pageSize"] == 100


async def test_order_is_newest_first_with_id_tiebreak(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    same_time = await _tickets(db_session, user, 4)
    for ticket in same_time:
        ticket.created_at = T0
    await db_session.flush()

    first = _ids(await _list(client, user))
    assert first == sorted((str(t.id) for t in same_time), reverse=True)
    assert _ids(await _list(client, user)) == first

    page_one = _ids(await _list(client, user, {"pageSize": 2, "page": 1}))
    page_two = _ids(await _list(client, user, {"pageSize": 2, "page": 2}))
    assert page_one + page_two == first


# --- scope ------------------------------------------------------------------------------------


async def test_user_sees_only_created_or_assigned_even_with_filters_and_search(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user, other, agent = await _users(db_session, Role.USER, Role.USER, Role.AGENT)
    mine = make_ticket(creator=user, priority=TicketPriority.HIGH)
    mine.title = "Mine shared keyword"
    assigned = make_ticket(creator=other, assignee=user, priority=TicketPriority.HIGH)
    assigned.title = "Assigned shared keyword"
    theirs = make_ticket(creator=other, assignee=agent, priority=TicketPriority.HIGH)
    theirs.title = "Theirs shared keyword"
    db_session.add_all([mine, assigned, theirs])
    await db_session.flush()

    expected = {str(mine.id), str(assigned.id)}
    assert set(_ids(await _list(client, user))) == expected
    filtered = await _list(client, user, {"search": "shared keyword", "priority": "high"})
    assert set(_ids(filtered)) == expected
    assert filtered.json()["meta"]["total"] == 2
    unrelated = await _list(client, other, {"search": "Mine"})
    assert _ids(unrelated) == []


@pytest.mark.parametrize("role", [Role.AGENT, Role.ADMIN])
async def test_staff_see_all_tickets(
    client: httpx.AsyncClient, db_session: AsyncSession, role: Role
) -> None:
    staff, a, b = await _users(db_session, role, Role.USER, Role.USER)
    await _tickets(db_session, a, 2)
    await _tickets(db_session, b, 1)
    response = await _list(client, staff)
    assert response.json()["meta"]["total"] == 3


# --- filters and search -----------------------------------------------------------------------


async def test_multi_value_status_and_priority_filters(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (staff,) = await _users(db_session, Role.ADMIN)
    open_low = make_ticket(creator=staff, priority=TicketPriority.LOW)
    prog_high = make_ticket(
        creator=staff, status=TicketStatus.IN_PROGRESS, priority=TicketPriority.HIGH
    )
    done_high = make_ticket(
        creator=staff, status=TicketStatus.RESOLVED, priority=TicketPriority.HIGH
    )
    open_urgent = make_ticket(creator=staff, priority=TicketPriority.URGENT)
    db_session.add_all([open_low, prog_high, done_high, open_urgent])
    await db_session.flush()

    repeated = await client.get(
        f"{URL}?status=open&status=in_progress", headers=auth_headers(staff)
    )
    assert set(_ids(repeated)) == {str(open_low.id), str(prog_high.id), str(open_urgent.id)}

    comma = await _list(client, staff, {"status": "open,in_progress", "priority": "high,urgent"})
    assert set(_ids(comma)) == {str(prog_high.id), str(open_urgent.id)}

    single = await _list(client, staff, {"status": "resolved"})
    assert _ids(single) == [str(done_high.id)]


async def test_search_matches_title_or_description_case_insensitively(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (staff,) = await _users(db_session, Role.AGENT)
    in_title = make_ticket(creator=staff)
    in_title.title = "VPN keeps dropping"
    in_description = make_ticket(creator=staff)
    in_description.description = "The vpn client disconnects every hour."
    unrelated = make_ticket(creator=staff)
    db_session.add_all([in_title, in_description, unrelated])
    await db_session.flush()

    response = await _list(client, staff, {"search": "VpN"})
    assert set(_ids(response)) == {str(in_title.id), str(in_description.id)}


@pytest.mark.parametrize(
    ("term", "title"),
    [("100%", "Discount 100% off"), ("a_b", "Name a_b here"), ("back\\slash", "Path back\\slash")],
)
async def test_wildcards_in_search_match_literally(
    client: httpx.AsyncClient, db_session: AsyncSession, term: str, title: str
) -> None:
    (staff,) = await _users(db_session, Role.AGENT)
    literal = make_ticket(creator=staff)
    literal.title = title
    decoy_a = make_ticket(creator=staff)
    decoy_a.title = "Discount 100 percent and axb"
    decoy_b = make_ticket(creator=staff)
    decoy_b.title = "Path backXslash"
    db_session.add_all([literal, decoy_a, decoy_b])
    await db_session.flush()

    response = await _list(client, staff, {"search": term})
    assert _ids(response) == [str(literal.id)]


async def test_lone_wildcard_does_not_match_everything(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (staff,) = await _users(db_session, Role.AGENT)
    await _tickets(db_session, staff, 3)
    for term in ("%", "_"):
        response = await _list(client, staff, {"search": term})
        assert response.json()["meta"]["total"] == 0


# --- query count ------------------------------------------------------------------------------


async def test_listing_uses_a_constant_number_of_queries(
    client: httpx.AsyncClient, db_session: AsyncSession, db_connection: AsyncConnection
) -> None:
    (staff,) = await _users(db_session, Role.ADMIN)
    statements: list[str] = []

    def count(_: object, __: object, statement: str, *args: object) -> None:
        statements.append(statement)

    event.listen(db_connection.sync_connection, "before_cursor_execute", count)
    try:
        await _tickets(db_session, staff, 2)
        statements.clear()
        await _list(client, staff, {"pageSize": 100})
        few = len(statements)

        await _tickets(db_session, staff, 20)
        statements.clear()
        response = await _list(client, staff, {"pageSize": 100})
        many = len(statements)
    finally:
        event.remove(db_connection.sync_connection, "before_cursor_execute", count)

    assert len(response.json()["data"]) == 22
    assert many == few
