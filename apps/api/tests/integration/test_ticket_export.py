"""`GET /tickets/export`: scope, format, streaming and routing (phase 8, FR-23)."""

import csv
import io
import uuid

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.core.actor import Actor
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import Role, User
from app.schemas.ticket_query import TicketFilter
from app.services.ticket import EXPORT_COLUMNS, TicketService
from tests.factories import auth_headers, make_ticket, make_user

URL = "/api/v1/tickets/export"
BOM = "\ufeff"


async def _users(db_session: AsyncSession, *roles: Role) -> list[User]:
    users = [make_user(role=role) for role in roles]
    db_session.add_all(users)
    await db_session.flush()
    return users


def _parse(text: str) -> list[list[str]]:
    assert text.startswith(BOM)
    return list(csv.reader(io.StringIO(text.removeprefix(BOM), newline="")))


async def _export(client: httpx.AsyncClient, user: User, query: str = "") -> httpx.Response:
    return await client.get(f"{URL}{query}", headers=auth_headers(user))


async def test_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.get(URL)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


async def test_invalid_filter_is_422_envelope(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    response = await _export(client, user, "?status=bogus")
    assert response.status_code == 422
    assert response.json()["success"] is False


@pytest.mark.parametrize("role", [Role.USER, Role.AGENT, Role.ADMIN])
async def test_every_role_exports_only_tickets_it_created(
    client: httpx.AsyncClient, db_session: AsyncSession, role: Role
) -> None:
    me, other = await _users(db_session, role, Role.USER)
    mine = make_ticket(creator=me)
    theirs = make_ticket(creator=other)
    assigned_to_me = make_ticket(creator=other, assignee=me)
    db_session.add_all([mine, theirs, assigned_to_me])
    await db_session.flush()

    response = await _export(client, me)

    assert response.status_code == 200
    rows = _parse(response.text)
    assert [row[0] for row in rows[1:]] == [str(mine.id)]


async def test_headers_and_content_type(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (me,) = await _users(db_session, Role.USER)
    db_session.add(make_ticket(creator=me, status=TicketStatus.RESOLVED))
    await db_session.flush()

    response = await _export(client, me)

    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["content-disposition"].startswith('attachment; filename="tickets-')
    assert response.content.startswith(b"\xef\xbb\xbf")
    assert response.text.removeprefix(BOM).startswith("ID,Title,Description,Status,Priority,")
    assert "\r\n" in response.text
    rows = _parse(response.text)
    assert rows[0] == list(EXPORT_COLUMNS)
    assert rows[1][3:5] == ["resolved", "medium"]


async def test_zero_tickets_is_headers_only(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (me,) = await _users(db_session, Role.USER)
    response = await _export(client, me)
    assert response.status_code == 200
    assert response.content == (BOM + ",".join(EXPORT_COLUMNS) + "\r\n").encode()


async def test_quoting_and_injection_are_applied_to_cells(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (me,) = await _users(db_session, Role.USER)
    ticket = make_ticket(creator=me)
    ticket.title = '=HYPERLINK("http://x","click")'
    ticket.description = 'line one, with "quotes"\nline two ✓ 你好'
    db_session.add(ticket)
    await db_session.flush()

    rows = _parse((await _export(client, me)).text)

    assert rows[1][1] == '\'=HYPERLINK("http://x","click")'
    assert rows[1][2] == 'line one, with "quotes"\nline two ✓ 你好'


async def test_honours_listing_filters(client: httpx.AsyncClient, db_session: AsyncSession) -> None:
    (me,) = await _users(db_session, Role.USER)
    keep = make_ticket(creator=me, status=TicketStatus.OPEN, priority=TicketPriority.HIGH)
    keep.title = "VPN broken"
    wrong_status = make_ticket(creator=me, status=TicketStatus.CLOSED, priority=TicketPriority.HIGH)
    wrong_status.title = "VPN old"
    wrong_search = make_ticket(creator=me, status=TicketStatus.OPEN, priority=TicketPriority.HIGH)
    db_session.add_all([keep, wrong_status, wrong_search])
    await db_session.flush()

    response = await _export(client, me, "?status=open&priority=high&search=vpn")

    assert [row[0] for row in _parse(response.text)[1:]] == [str(keep.id)]


async def test_search_wildcards_are_literal(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (me,) = await _users(db_session, Role.USER)
    db_session.add_all([make_ticket(creator=me), make_ticket(creator=me)])
    await db_session.flush()
    rows = _parse((await _export(client, me, "?search=%25")).text)
    assert len(rows) == 1  # header only: '%' matched nothing literally


async def test_export_route_is_not_shadowed_by_ticket_id(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (me,) = await _users(db_session, Role.USER)
    response = await _export(client, me)
    assert response.status_code == 200  # a shadowed route would be 422 (not a UUID)
    assert response.headers["content-type"].startswith("text/csv")


async def test_row_cap_is_enforced(db_session: AsyncSession) -> None:
    (me,) = await _users(db_session, Role.USER)
    db_session.add_all([make_ticket(creator=me) for _ in range(7)])
    await db_session.flush()

    chunks = TicketService(db_session).export_csv(
        Actor(id=me.id, role=me.role),
        TicketFilter(),
        batch_size=3,
        max_rows=5,
        statement_timeout_ms=5000,
    )
    rows = _parse("".join([chunk async for chunk in chunks]))

    assert len(rows) - 1 == 5


async def test_streams_large_export_in_batches(
    db_session: AsyncSession, db_connection: AsyncConnection
) -> None:
    (me,) = await _users(db_session, Role.USER)
    total = 5200
    now_tickets: list[Ticket] = [make_ticket(creator=me) for _ in range(total)]
    db_session.add_all(now_tickets)
    await db_session.flush()
    db_session.expunge_all()

    selects: list[str] = []

    def count(_c: object, _cur: object, statement: str, *_a: object) -> None:
        if statement.lstrip().upper().startswith("SELECT") and "FROM tickets" in statement:
            selects.append(statement)

    event.listen(db_connection.sync_connection, "before_cursor_execute", count)
    try:
        chunks = TicketService(db_session).export_csv(
            Actor(id=me.id, role=me.role),
            TicketFilter(),
            batch_size=1000,
            max_rows=10_000,
            statement_timeout_ms=30_000,
        )
        first = await anext(chunks)
        # Lazy: only the first batch has been read, and the session holds none of it.
        assert len(selects) == 1
        assert len(db_session.identity_map) == 0
        rest = [chunk async for chunk in chunks]
    finally:
        event.remove(db_connection.sync_connection, "before_cursor_execute", count)

    assert len(selects) == 6  # 5 full batches + 1 partial, never one big query
    assert len(_parse(first + "".join(rest))) - 1 == total
    assert len({row[0] for row in _parse(first + "".join(rest))[1:]}) == total


async def test_keyset_batches_do_not_skip_or_repeat_equal_timestamps(
    db_session: AsyncSession,
) -> None:
    (me,) = await _users(db_session, Role.USER)
    # One transaction => created_at is identical for every row, so the id tiebreak decides.
    db_session.add_all([make_ticket(creator=me) for _ in range(10)])
    await db_session.flush()

    chunks = TicketService(db_session).export_csv(
        Actor(id=me.id, role=me.role),
        TicketFilter(),
        batch_size=3,
        max_rows=100,
        statement_timeout_ms=5000,
    )
    ids = [row[0] for row in _parse("".join([c async for c in chunks]))[1:]]

    assert len(ids) == 10
    assert len(set(ids)) == 10
    assert all(uuid.UUID(i) for i in ids)
