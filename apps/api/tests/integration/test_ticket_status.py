"""Status state machine, role matrix, terminal immutability and delete (phase 6)."""

import uuid

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.errors import ForbiddenError, InvalidStatusTransitionError, NotFoundError
from app.models.comment import Comment
from app.models.ticket import Ticket, TicketStatus
from app.models.user import Role, User
from app.services.ticket import TicketService
from tests.factories import auth_headers, make_comment, make_ticket, make_user

API = "/api/v1"
STATUSES = [s.value for s in TicketStatus]

# Hand-written, independent of app.domain.ticket_state: the legal moves from each status.
LEGAL: dict[str, set[str]] = {
    "open": {"in_progress", "cancelled"},
    "in_progress": {"resolved", "cancelled"},
    "resolved": {"closed", "cancelled"},
    "closed": set(),
    "cancelled": set(),
}


def _expected(role: str, current: str, target: str) -> str:
    """Outcome of `role` moving a ticket from `current` to `target` (hand-written rules)."""
    if role == "user":
        return "403"
    if current == target:
        return "noop"
    return "ok" if target in LEGAL[current] else "400"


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


def _error(response: httpx.Response) -> dict[str, object]:
    body = response.json()
    assert body["success"] is False
    error: dict[str, object] = body["error"]
    return error


async def _set_status(
    client: httpx.AsyncClient, ticket: Ticket, actor: User, status: str
) -> httpx.Response:
    return await client.patch(
        f"{API}/tickets/{ticket.id}/status", json={"status": status}, headers=auth_headers(actor)
    )


# --- from x to x role matrix ------------------------------------------------------------------


@pytest.mark.parametrize("role", ["user", "agent", "admin"])
@pytest.mark.parametrize("current", STATUSES)
@pytest.mark.parametrize("target", STATUSES)
async def test_status_matrix_over_http(
    client: httpx.AsyncClient, db_session: AsyncSession, role: str, current: str, target: str
) -> None:
    creator, actor = await _users(db_session, Role.USER, Role(role))
    # A user acts on their own ticket: visible, so the refusal is 403 rather than 404.
    owner = actor if role == "user" else creator
    ticket = await _ticket(db_session, creator=owner, status=TicketStatus(current))
    response = await _set_status(client, ticket, actor, target)

    outcome = _expected(role, current, target)
    if outcome == "ok":
        assert response.status_code == 200
        assert response.json()["data"]["status"] == target
    elif outcome == "noop":
        assert response.status_code == 200
        assert response.json()["data"]["status"] == current
    elif outcome == "403":
        assert response.status_code == 403
        assert _error(response)["code"] == "FORBIDDEN"
    else:
        assert response.status_code == 400
        error = _error(response)
        assert error["code"] == "INVALID_STATUS_TRANSITION"
        assert error["details"] == {
            "from": current,
            "to": target,
            "allowed": sorted(LEGAL[current], key=STATUSES.index),
        }
    await db_session.refresh(ticket)
    assert ticket.status.value == (target if outcome == "ok" else current)


@pytest.mark.parametrize("role", ["user", "agent", "admin"])
@pytest.mark.parametrize("current", STATUSES)
@pytest.mark.parametrize("target", STATUSES)
async def test_status_matrix_at_service_level(
    db_session: AsyncSession, role: str, current: str, target: str
) -> None:
    creator, actor_user = await _users(db_session, Role.USER, Role(role))
    owner = actor_user if role == "user" else creator
    ticket = await _ticket(db_session, creator=owner, status=TicketStatus(current))
    service = TicketService(db_session)
    actor = Actor(id=actor_user.id, role=actor_user.role)

    outcome = _expected(role, current, target)
    if outcome == "403":
        with pytest.raises(ForbiddenError):
            await service.change_status(actor, ticket.id, TicketStatus(target))
    elif outcome == "400":
        with pytest.raises(InvalidStatusTransitionError):
            await service.change_status(actor, ticket.id, TicketStatus(target))
    else:
        updated = await service.change_status(actor, ticket.id, TicketStatus(target))
        assert updated.status.value == (target if outcome == "ok" else current)


# --- named edge cases -------------------------------------------------------------------------


async def test_skip_state_is_rejected_with_details(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    response = await _set_status(client, ticket, agent, "resolved")
    assert response.status_code == 400
    assert _error(response)["details"] == {
        "from": "open",
        "to": "resolved",
        "allowed": ["in_progress", "cancelled"],
    }


async def test_same_status_is_a_noop_that_does_not_touch_updated_at(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator, status=TicketStatus.IN_PROGRESS)
    before = ticket.updated_at
    response = await _set_status(client, ticket, agent, "in_progress")
    assert response.status_code == 200
    await db_session.refresh(ticket)
    assert ticket.updated_at == before


async def test_invisible_and_missing_tickets_are_404_before_any_role_check(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, stranger = await _users(db_session, Role.USER, Role.USER)
    ticket = await _ticket(db_session, creator=creator)
    for ticket_id in (ticket.id, uuid.uuid4()):
        response = await client.patch(
            f"{API}/tickets/{ticket_id}/status",
            json={"status": "in_progress"},
            headers=auth_headers(stranger),
        )
        assert response.status_code == 404
        assert _error(response)["message"] == "Ticket not found"


async def test_assigned_user_sees_ticket_but_cannot_change_status(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, assignee = await _users(db_session, Role.USER, Role.USER)
    ticket = await _ticket(db_session, creator=creator, assignee=assignee)
    assert (await _set_status(client, ticket, assignee, "in_progress")).status_code == 403


@pytest.mark.parametrize(
    "payload", [{"status": "done"}, {}, {"status": None}, {"status": "open", "x": 1}]
)
async def test_status_validation_errors_are_422(
    client: httpx.AsyncClient, db_session: AsyncSession, payload: dict[str, object]
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    response = await client.patch(
        f"{API}/tickets/{ticket.id}/status", json=payload, headers=auth_headers(agent)
    )
    assert response.status_code == 422
    assert _error(response)["code"] == "VALIDATION_ERROR"


async def test_status_bad_id_is_422_and_unauthenticated_is_401(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (agent,) = await _users(db_session, Role.AGENT)
    bad = await client.patch(
        f"{API}/tickets/not-a-uuid/status", json={"status": "open"}, headers=auth_headers(agent)
    )
    assert bad.status_code == 422
    anon = await client.patch(f"{API}/tickets/{uuid.uuid4()}/status", json={"status": "open"})
    assert anon.status_code == 401


async def test_full_lifecycle_walks_to_closed(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    for status in ("in_progress", "resolved", "closed"):
        assert (await _set_status(client, ticket, agent, status)).status_code == 200
    assert (await _set_status(client, ticket, agent, "open")).status_code == 400


async def test_patch_and_put_cannot_set_status(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    response = await client.patch(
        f"{API}/tickets/{ticket.id}", json={"status": "closed"}, headers=auth_headers(agent)
    )
    assert response.status_code == 422
    await db_session.refresh(ticket)
    assert ticket.status is TicketStatus.OPEN


# --- allowedTransitions -----------------------------------------------------------------------


@pytest.mark.parametrize("role", ["user", "agent", "admin"])
@pytest.mark.parametrize("current", STATUSES)
async def test_allowed_transitions_in_payload(
    client: httpx.AsyncClient, db_session: AsyncSession, role: str, current: str
) -> None:
    creator, actor = await _users(db_session, Role.USER, Role(role))
    owner = actor if role == "user" else creator
    ticket = await _ticket(db_session, creator=owner, status=TicketStatus(current))
    expected = [] if role == "user" else sorted(LEGAL[current], key=STATUSES.index)

    detail = await client.get(f"{API}/tickets/{ticket.id}", headers=auth_headers(actor))
    assert detail.json()["data"]["allowedTransitions"] == expected
    listing = await client.get(f"{API}/tickets", headers=auth_headers(actor))
    assert [t["allowedTransitions"] for t in listing.json()["data"]] == [expected]


# --- terminal immutability on every write path ------------------------------------------------


@pytest.mark.parametrize("status", [TicketStatus.CLOSED, TicketStatus.CANCELLED])
async def test_terminal_tickets_reject_every_edit_path_but_allow_comments_and_delete(
    client: httpx.AsyncClient, db_session: AsyncSession, status: TicketStatus
) -> None:
    creator, agent, admin = await _users(db_session, Role.USER, Role.AGENT, Role.ADMIN)
    ticket = await _ticket(db_session, creator=creator, status=status)
    url = f"{API}/tickets/{ticket.id}"
    original_title = ticket.title

    for actor in (creator, agent, admin):
        patch = await client.patch(url, json={"title": "Edited"}, headers=auth_headers(actor))
        assert patch.status_code == 409
        assert _error(patch)["code"] == "TICKET_NOT_EDITABLE"
    for actor in (agent, admin):
        put = await client.put(
            f"{url}/assignee", json={"assignedToId": str(agent.id)}, headers=auth_headers(actor)
        )
        assert put.status_code == 409
        for target in STATUSES:
            moved = await _set_status(client, ticket, actor, target)
            assert moved.status_code == (200 if target == status.value else 400)

    comment = await client.post(
        f"{url}/comments", json={"body": "Still talking"}, headers=auth_headers(creator)
    )
    assert comment.status_code == 201

    await db_session.refresh(ticket)
    assert (ticket.status, ticket.title, ticket.assignee_id) == (status, original_title, None)
    assert (await client.delete(url, headers=auth_headers(admin))).status_code == 204


# --- last write wins --------------------------------------------------------------------------


async def test_sequential_updates_last_write_wins_without_corruption(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent, admin = await _users(db_session, Role.USER, Role.AGENT, Role.ADMIN)
    ticket = await _ticket(db_session, creator=creator)
    url = f"{API}/tickets/{ticket.id}"
    first = await client.patch(url, json={"title": "From agent"}, headers=auth_headers(agent))
    second = await client.patch(
        url, json={"title": "From admin", "priority": "urgent"}, headers=auth_headers(admin)
    )
    assert (first.status_code, second.status_code) == (200, 200)
    await _set_status(client, ticket, agent, "in_progress")
    data = (await client.get(url, headers=auth_headers(creator))).json()["data"]
    assert data["title"] == "From admin"
    assert data["priority"] == "urgent"
    assert data["status"] == "in_progress"
    assert data["description"] == ticket.description


# --- delete (admin only, comments cascade) ----------------------------------------------------


@pytest.mark.parametrize(
    ("who", "status"), [("admin", 204), ("agent", 403), ("creator", 403), ("stranger", 404)]
)
async def test_delete_matrix_and_comments_cascade(
    client: httpx.AsyncClient, db_session: AsyncSession, who: str, status: int
) -> None:
    creator, stranger, agent, admin = await _users(
        db_session, Role.USER, Role.USER, Role.AGENT, Role.ADMIN
    )
    ticket = await _ticket(db_session, creator=creator)
    db_session.add(make_comment(ticket=ticket, author=creator))
    await db_session.flush()
    people = {"creator": creator, "stranger": stranger, "agent": agent, "admin": admin}

    response = await client.delete(f"{API}/tickets/{ticket.id}", headers=auth_headers(people[who]))
    assert response.status_code == status
    comments = await db_session.scalar(
        select(func.count()).select_from(Comment).where(Comment.ticket_id == ticket.id)
    )
    if status == 204:
        assert comments == 0
        gone = await client.get(f"{API}/tickets/{ticket.id}", headers=auth_headers(admin))
        assert gone.status_code == 404
    else:
        assert comments == 1
        assert _error(response)["code"] == ("FORBIDDEN" if status == 403 else "NOT_FOUND")


async def test_delete_missing_unauthenticated_and_bad_id(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (admin,) = await _users(db_session, Role.ADMIN)
    missing = await client.delete(f"{API}/tickets/{uuid.uuid4()}", headers=auth_headers(admin))
    assert missing.status_code == 404
    assert (await client.delete(f"{API}/tickets/{uuid.uuid4()}")).status_code == 401
    bad = await client.delete(f"{API}/tickets/nope", headers=auth_headers(admin))
    assert bad.status_code == 422


async def test_service_change_status_on_missing_ticket_is_not_found(
    db_session: AsyncSession,
) -> None:
    (agent,) = await _users(db_session, Role.AGENT)
    with pytest.raises(NotFoundError):
        await TicketService(db_session).change_status(
            Actor(id=agent.id, role=agent.role), uuid.uuid4(), TicketStatus.IN_PROGRESS
        )
