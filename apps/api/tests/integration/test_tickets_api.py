import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import Ticket, TicketStatus
from app.models.user import Role, User
from tests.factories import auth_headers, make_ticket, make_user

API = "/api/v1"
VALID = {"title": "Printer is jammed", "description": "The printer on floor two jams on every job."}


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


# --- create -----------------------------------------------------------------------------------


@pytest.mark.parametrize("role", list(Role))
async def test_any_role_can_create_a_ticket(
    client: httpx.AsyncClient, db_session: AsyncSession, role: Role
) -> None:
    (user,) = await _users(db_session, role)
    response = await client.post(f"{API}/tickets", json=VALID, headers=auth_headers(user))
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["creatorId"] == str(user.id)
    assert data["status"] == "open"
    assert data["assignedToId"] is None
    assert data["priority"] == "medium"
    assert data["title"] == VALID["title"]
    assert {"createdAt", "updatedAt"} <= data.keys()


async def test_create_ignores_nothing_and_rejects_creator_spoofing(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user, victim = await _users(db_session, Role.USER, Role.USER)
    for field, value in [
        ("creatorId", str(victim.id)),
        ("status", "closed"),
        ("assignedToId", str(victim.id)),
    ]:
        response = await client.post(
            f"{API}/tickets", json={**VALID, field: value}, headers=auth_headers(user)
        )
        assert response.status_code == 422, field
        assert _error(response)["code"] == "VALIDATION_ERROR"


async def test_create_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.post(f"{API}/tickets", json=VALID)
    assert response.status_code == 401
    assert _error(response)["code"] == "UNAUTHENTICATED"


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({**VALID, "title": "ab"}, "title"),
        ({**VALID, "title": "t" * 201}, "title"),
        ({**VALID, "title": "   "}, "title"),
        ({**VALID, "description": "too short"}, "description"),
        ({**VALID, "description": "d" * 5001}, "description"),
        ({**VALID, "priority": "critical"}, "priority"),
        ({"description": VALID["description"]}, "title"),
        ({"title": VALID["title"]}, "description"),
    ],
)
async def test_create_validation_errors_are_field_level(
    client: httpx.AsyncClient, db_session: AsyncSession, payload: dict[str, str], field: str
) -> None:
    (user,) = await _users(db_session, Role.USER)
    response = await client.post(f"{API}/tickets", json=payload, headers=auth_headers(user))
    assert response.status_code == 422
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert field in {item["field"] for item in error["details"]}  # type: ignore[attr-defined]


async def test_create_accepts_boundary_lengths(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (user,) = await _users(db_session, Role.USER)
    payload = {"title": "abc", "description": "d" * 10, "priority": "urgent"}
    assert (
        await client.post(f"{API}/tickets", json=payload, headers=auth_headers(user))
    ).status_code == 201
    payload = {"title": "t" * 200, "description": "d" * 5000}
    assert (
        await client.post(f"{API}/tickets", json=payload, headers=auth_headers(user))
    ).status_code == 201


# --- read -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("who", "status"),
    [("creator", 200), ("assignee", 200), ("stranger", 404), ("agent", 200), ("admin", 200)],
)
async def test_get_visibility(
    client: httpx.AsyncClient, db_session: AsyncSession, who: str, status: int
) -> None:
    creator, stranger, agent, admin, assignee = await _users(
        db_session, Role.USER, Role.USER, Role.AGENT, Role.ADMIN, Role.AGENT
    )
    ticket = await _ticket(db_session, creator=creator, assignee=assignee)
    people = {
        "creator": creator,
        "stranger": stranger,
        "agent": agent,
        "admin": admin,
        "assignee": assignee,
    }
    response = await client.get(f"{API}/tickets/{ticket.id}", headers=auth_headers(people[who]))
    assert response.status_code == status
    if status == 404:
        error = _error(response)
        assert error["code"] == "NOT_FOUND"
        assert error["message"] == "Ticket not found"
    else:
        assert response.json()["data"]["id"] == str(ticket.id)


async def test_get_unknown_ticket_is_404_and_bad_id_is_422(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    (admin,) = await _users(db_session, Role.ADMIN)
    headers = auth_headers(admin)
    assert (await client.get(f"{API}/tickets/{uuid.uuid4()}", headers=headers)).status_code == 404
    assert (await client.get(f"{API}/tickets/not-a-uuid", headers=headers)).status_code in (
        404,
        422,
    )


async def test_get_requires_authentication(client: httpx.AsyncClient) -> None:
    assert (await client.get(f"{API}/tickets/{uuid.uuid4()}")).status_code == 401


# --- update -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("who", "status"),
    [("creator", 200), ("stranger", 404), ("agent", 200), ("admin", 200)],
)
async def test_patch_matrix(
    client: httpx.AsyncClient, db_session: AsyncSession, who: str, status: int
) -> None:
    creator, stranger, agent, admin = await _users(
        db_session, Role.USER, Role.USER, Role.AGENT, Role.ADMIN
    )
    ticket = await _ticket(db_session, creator=creator)
    people = {"creator": creator, "stranger": stranger, "agent": agent, "admin": admin}
    response = await client.patch(
        f"{API}/tickets/{ticket.id}",
        json={"title": "Updated title", "priority": "urgent"},
        headers=auth_headers(people[who]),
    )
    assert response.status_code == status
    if status == 200:
        data = response.json()["data"]
        assert (data["title"], data["priority"]) == ("Updated title", "urgent")
        assert data["description"] == ticket.description
    else:
        assert _error(response)["code"] == "NOT_FOUND"


async def test_patch_by_assigned_user_is_403(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, other = await _users(db_session, Role.USER, Role.USER)
    ticket = await _ticket(db_session, creator=creator, assignee=other)
    response = await client.patch(
        f"{API}/tickets/{ticket.id}", json={"title": "Hijacked"}, headers=auth_headers(other)
    )
    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": None},
        {"title": "ab"},
        {"description": "short"},
        {"status": "closed"},
        {"assignedToId": None},
        {"creatorId": str(uuid.uuid4())},
    ],
)
async def test_patch_validation_errors(
    client: httpx.AsyncClient, db_session: AsyncSession, payload: dict[str, object]
) -> None:
    (creator,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=creator)
    response = await client.patch(
        f"{API}/tickets/{ticket.id}", json=payload, headers=auth_headers(creator)
    )
    assert response.status_code == 422
    assert _error(response)["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("status", [TicketStatus.CLOSED, TicketStatus.CANCELLED])
async def test_patch_terminal_ticket_is_409(
    client: httpx.AsyncClient, db_session: AsyncSession, status: TicketStatus
) -> None:
    (creator,) = await _users(db_session, Role.USER)
    ticket = await _ticket(db_session, creator=creator, status=status)
    response = await client.patch(
        f"{API}/tickets/{ticket.id}", json={"title": "Too late"}, headers=auth_headers(creator)
    )
    assert response.status_code == 409
    assert _error(response)["code"] == "TICKET_NOT_EDITABLE"


async def test_patch_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.patch(f"{API}/tickets/{uuid.uuid4()}", json={"title": "Anything"})
    assert response.status_code == 401


# --- assign -----------------------------------------------------------------------------------


async def _assign(
    client: httpx.AsyncClient, ticket: Ticket, actor: User, assignee_id: object
) -> httpx.Response:
    return await client.put(
        f"{API}/tickets/{ticket.id}/assignee",
        json={"assignedToId": assignee_id},
        headers=auth_headers(actor),
    )


@pytest.mark.parametrize("who", [Role.AGENT, Role.ADMIN])
async def test_staff_can_assign_and_unassign(
    client: httpx.AsyncClient, db_session: AsyncSession, who: Role
) -> None:
    creator, actor, target = await _users(db_session, Role.USER, who, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    response = await _assign(client, ticket, actor, str(target.id))
    assert response.status_code == 200
    assert response.json()["data"]["assignedToId"] == str(target.id)
    response = await _assign(client, ticket, actor, None)
    assert response.status_code == 200
    assert response.json()["data"]["assignedToId"] is None


async def test_user_cannot_assign_even_their_own_ticket(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    response = await _assign(client, ticket, creator, str(agent.id))
    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"


async def test_assign_unknown_user_is_404(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    response = await _assign(client, ticket, agent, str(uuid.uuid4()))
    assert response.status_code == 404
    error = _error(response)
    assert (error["code"], error["message"]) == ("NOT_FOUND", "Assignee not found")


async def test_assign_user_role_assignee_is_403(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    response = await _assign(client, ticket, agent, str(creator.id))
    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"


async def test_assign_missing_ticket_is_404_and_terminal_is_409(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    missing = make_ticket(creator=creator)
    missing.id = uuid.uuid4()
    assert (await _assign(client, missing, agent, str(agent.id))).status_code == 404
    closed = await _ticket(db_session, creator=creator, status=TicketStatus.CLOSED)
    response = await _assign(client, closed, agent, str(agent.id))
    assert response.status_code == 409
    assert _error(response)["code"] == "TICKET_NOT_EDITABLE"


async def test_assign_validation_errors(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    assert (await _assign(client, ticket, agent, "not-a-uuid")).status_code == 422
    empty = await client.put(
        f"{API}/tickets/{ticket.id}/assignee", json={}, headers=auth_headers(agent)
    )
    assert empty.status_code == 422


async def test_assigned_user_gains_access(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    creator, agent = await _users(db_session, Role.USER, Role.AGENT)
    ticket = await _ticket(db_session, creator=creator)
    await _assign(client, ticket, agent, str(agent.id))
    response = await client.get(f"{API}/tickets/{ticket.id}", headers=auth_headers(agent))
    assert response.status_code == 200


async def test_assign_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.put(
        f"{API}/tickets/{uuid.uuid4()}/assignee", json={"assignedToId": None}
    )
    assert response.status_code == 401


# --- GET /users/team --------------------------------------------------------------------------


@pytest.mark.parametrize("role", list(Role))
async def test_team_lists_active_agents_and_admins_for_every_role(
    client: httpx.AsyncClient, db_session: AsyncSession, role: Role
) -> None:
    caller, agent, admin = await _users(db_session, role, Role.AGENT, Role.ADMIN)
    inactive = make_user(role=Role.AGENT, is_active=False)
    plain = make_user(role=Role.USER)
    db_session.add_all([inactive, plain])
    await db_session.flush()

    response = await client.get(f"{API}/users/team", headers=auth_headers(caller))
    assert response.status_code == 200
    members = response.json()["data"]
    ids = {m["id"] for m in members}
    assert {str(agent.id), str(admin.id)} <= ids
    assert str(inactive.id) not in ids
    assert str(plain.id) not in ids
    assert {m["role"] for m in members} <= {"agent", "admin"}
    assert all(set(m) == {"id", "name", "role"} for m in members)  # no emails leak


async def test_team_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.get(f"{API}/users/team")
    assert response.status_code == 401
    assert _error(response)["code"] == "UNAUTHENTICATED"
