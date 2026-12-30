import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.models.comment import Comment
from app.models.ticket import Ticket, TicketStatus
from app.models.user import Role, User
from app.repositories.ticket import TicketRepository
from tests.factories import auth_headers, make_comment, make_ticket, make_user

API = "/api/v1"


async def _users(db_session: AsyncSession, *roles: Role) -> list[User]:
    users = [make_user(role=role) for role in roles]
    db_session.add_all(users)
    await db_session.flush()
    return users


async def _ticket(db_session: AsyncSession, **kwargs: object) -> Ticket:
    ticket = make_ticket(**kwargs)  # type: ignore[arg-type]  # factory kwargs forwarded by tests
    db_session.add(ticket)
    await db_session.flush()
    return ticket


def _url(ticket: Ticket | uuid.UUID) -> str:
    ticket_id = ticket if isinstance(ticket, uuid.UUID) else ticket.id
    return f"{API}/tickets/{ticket_id}/comments"


def _error(response: httpx.Response) -> dict[str, object]:
    body = response.json()
    assert body["success"] is False
    error: dict[str, object] = body["error"]
    return error


# --- create -----------------------------------------------------------------------------------


async def test_author_comments_and_response_has_author_fields(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    response = await client.post(
        _url(ticket), json={"body": "  Still broken  "}, headers=auth_headers(user)
    )
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["body"] == "Still broken"
    assert data["authorId"] == str(user.id)
    assert data["authorName"] == user.full_name
    assert data["authorRole"] == "user"
    assert data["ticketId"] == str(ticket.id)
    assert "createdAt" in data


async def test_author_cannot_be_spoofed(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user, other = await _users(db_session, Role.USER, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    spoof = await client.post(
        _url(ticket), json={"body": "hi", "authorId": str(other.id)}, headers=auth_headers(user)
    )
    assert spoof.status_code == 422


@pytest.mark.parametrize(
    "body", [{"body": ""}, {"body": "   "}, {"body": "x" * 2001}, {}, {"body": 5}]
)
async def test_invalid_body_is_422(
    client: httpx.AsyncClient, db_session: AsyncSession, body: dict[str, object]
) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    response = await client.post(_url(ticket), json=body, headers=auth_headers(user))
    assert response.status_code == 422
    assert _error(response)["code"] == "VALIDATION_ERROR"


async def test_max_length_body_is_accepted(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    response = await client.post(
        _url(ticket), json={"body": "x" * 2000}, headers=auth_headers(user)
    )
    assert response.status_code == 201


async def test_non_uuid_ticket_id_is_422(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    response = await client.get(f"{API}/tickets/not-a-uuid/comments", headers=auth_headers(user))
    assert response.status_code == 422


async def test_requires_authentication(client: httpx.AsyncClient, db_session: AsyncSession) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    assert (await client.get(_url(ticket))).status_code == 401
    post = await client.post(_url(ticket), json={"body": "hi"})
    assert post.status_code == 401
    assert _error(post)["code"] == "UNAUTHENTICATED"


async def test_html_is_stored_verbatim_not_interpreted(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    payload = "<script>alert(1)</script>"
    response = await client.post(_url(ticket), json={"body": payload}, headers=auth_headers(user))
    assert response.json()["data"]["body"] == payload


# --- visibility -------------------------------------------------------------------------------


async def test_stranger_gets_404_on_read_and_write_and_nothing_is_stored(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    owner, stranger = await _users(db_session, Role.USER, Role.USER)
    ticket = await _ticket(db_session, creator=owner)
    headers = auth_headers(stranger)

    read = await client.get(_url(ticket), headers=headers)
    write = await client.post(_url(ticket), json={"body": "let me in"}, headers=headers)
    for response in (read, write):
        assert response.status_code == 404
        error = _error(response)
        assert error["code"] == "NOT_FOUND"
        assert error["message"] == "Ticket not found"
    count = await db_session.scalar(select(func.count()).select_from(Comment))
    assert count == 0


async def test_missing_ticket_looks_like_invisible_ticket(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    response = await client.get(_url(uuid.uuid4()), headers=auth_headers(user))
    assert response.status_code == 404
    assert _error(response)["message"] == "Ticket not found"


@pytest.mark.parametrize("role", [Role.AGENT, Role.ADMIN])
async def test_staff_can_read_and_write_on_any_ticket(
    client: httpx.AsyncClient, db_session: AsyncSession, role: Role
) -> None:
    owner, staff = await _users(db_session, Role.USER, role)
    ticket = await _ticket(db_session, creator=owner)
    post = await client.post(_url(ticket), json={"body": "On it"}, headers=auth_headers(staff))
    assert post.status_code == 201
    assert post.json()["data"]["authorRole"] == role.value
    listing = await client.get(_url(ticket), headers=auth_headers(owner))
    assert [c["body"] for c in listing.json()["data"]] == ["On it"]


async def test_assigned_user_can_comment(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    owner, assignee = await _users(db_session, Role.USER, Role.USER)
    ticket = await _ticket(db_session, creator=owner, assignee=assignee)
    response = await client.post(_url(ticket), json={"body": "Hi"}, headers=auth_headers(assignee))
    assert response.status_code == 201


@pytest.mark.parametrize("status", [TicketStatus.CLOSED, TicketStatus.CANCELLED])
async def test_commenting_on_terminal_tickets_succeeds(
    client: httpx.AsyncClient, db_session: AsyncSession, status: TicketStatus
) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user, status=status)
    response = await client.post(_url(ticket), json={"body": "Thanks"}, headers=auth_headers(user))
    assert response.status_code == 201


async def test_comments_are_append_only(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.ADMIN)
    ticket = await _ticket(db_session, creator=user)
    created = await client.post(_url(ticket), json={"body": "x"}, headers=auth_headers(user))
    comment_url = f"{_url(ticket)}/{created.json()['data']['id']}"
    for method in ("PATCH", "PUT", "DELETE"):
        response = await client.request(
            method, comment_url, json={"body": "y"}, headers=auth_headers(user)
        )
        assert response.status_code in (404, 405)


# --- listing ----------------------------------------------------------------------------------


async def test_empty_thread(client: httpx.AsyncClient, db_session: AsyncSession) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    response = await client.get(_url(ticket), headers=auth_headers(user))
    assert response.status_code == 200
    body = response.json()
    assert body["data"] == []
    assert body["meta"] == {"page": 1, "pageSize": 50, "total": 0, "totalPages": 0}


async def test_oldest_first_with_author_names_and_only_this_ticket(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=user)
    other = await _ticket(db_session, creator=user)
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for i, (author, ticket_) in enumerate(
        [(agent, ticket), (user, ticket), (user, other), (agent, ticket)]
    ):
        comment = make_comment(ticket=ticket_, author=author, body=f"c{i}")
        comment.created_at = base + timedelta(minutes=10 - i)  # inserted newest-first
        db_session.add(comment)
    await db_session.flush()

    response = await client.get(_url(ticket), headers=auth_headers(user))
    data = response.json()["data"]
    assert [c["body"] for c in data] == ["c3", "c1", "c0"]
    assert [c["authorName"] for c in data] == [agent.full_name, user.full_name, agent.full_name]
    assert [c["authorRole"] for c in data] == ["agent", "user", "agent"]


async def test_pagination_and_cap(client: httpx.AsyncClient, db_session: AsyncSession) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for i in range(5):
        comment = make_comment(ticket=ticket, author=user, body=f"c{i}")
        comment.created_at = base + timedelta(minutes=i)
        db_session.add(comment)
    await db_session.flush()
    headers = auth_headers(user)

    first = await client.get(_url(ticket), params={"pageSize": 2}, headers=headers)
    assert [c["body"] for c in first.json()["data"]] == ["c0", "c1"]
    assert first.json()["meta"] == {"page": 1, "pageSize": 2, "total": 5, "totalPages": 3}
    last = await client.get(_url(ticket), params={"pageSize": 2, "page": 3}, headers=headers)
    assert [c["body"] for c in last.json()["data"]] == ["c4"]
    beyond = await client.get(_url(ticket), params={"pageSize": 2, "page": 9}, headers=headers)
    assert beyond.json()["data"] == []
    capped = await client.get(_url(ticket), params={"pageSize": 500}, headers=headers)
    assert capped.json()["meta"]["pageSize"] == 100
    bad = await client.get(_url(ticket), params={"page": 0}, headers=headers)
    assert bad.status_code == 422


async def test_listing_comments_uses_a_constant_number_of_queries(
    client: httpx.AsyncClient, db_session: AsyncSession, db_connection: AsyncConnection
) -> None:
    owner, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=owner)
    statements: list[str] = []

    def count(_: object, __: object, statement: str, *args: object) -> None:
        statements.append(statement)

    async def add(n: int) -> None:
        for i in range(n):
            db_session.add(make_comment(ticket=ticket, author=agent if i % 2 else owner))
        await db_session.flush()

    event.listen(db_connection.sync_connection, "before_cursor_execute", count)
    try:
        await add(2)
        statements.clear()
        await client.get(_url(ticket), headers=auth_headers(owner))
        few = len(statements)

        await add(20)
        statements.clear()
        response = await client.get(_url(ticket), headers=auth_headers(owner))
        many = len(statements)
    finally:
        event.remove(db_connection.sync_connection, "before_cursor_execute", count)

    assert len(response.json()["data"]) == 22
    assert many == few


# --- cascade and comment count ----------------------------------------------------------------


async def test_deleting_a_ticket_cascades_to_its_comments(db_session: AsyncSession) -> None:
    (user,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=user)
    survivor = await _ticket(db_session, creator=user)
    db_session.add_all(
        [
            make_comment(ticket=ticket, author=user),
            make_comment(ticket=ticket, author=user),
            make_comment(ticket=survivor, author=user),
        ]
    )
    await db_session.flush()

    await TicketRepository(db_session).delete(ticket)

    remaining = (await db_session.scalars(select(Comment.ticket_id))).all()
    assert remaining == [survivor.id]


async def test_comment_count_on_detail_list_and_after_comment(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    busy = await _ticket(db_session, creator=user)
    quiet = await _ticket(db_session, creator=user)
    db_session.add_all([make_comment(ticket=busy, author=user) for _ in range(3)])
    await db_session.flush()
    headers = auth_headers(user)

    detail = await client.get(f"{API}/tickets/{busy.id}", headers=headers)
    assert detail.json()["data"]["commentCount"] == 3
    listing = await client.get(f"{API}/tickets", headers=headers)
    counts = {t["id"]: t["commentCount"] for t in listing.json()["data"]}
    assert counts == {str(busy.id): 3, str(quiet.id): 0}

    await client.post(_url(quiet), json={"body": "first"}, headers=headers)
    detail = await client.get(f"{API}/tickets/{quiet.id}", headers=headers)
    assert detail.json()["data"]["commentCount"] == 1
    patched = await client.patch(
        f"{API}/tickets/{busy.id}", json={"title": "Renamed ticket"}, headers=headers
    )
    assert patched.json()["data"]["commentCount"] == 3
