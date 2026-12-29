"""Service-level RBAC matrix (role x relationship x action) against real Postgres."""

import uuid
from dataclasses import dataclass

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.errors import ForbiddenError, NotFoundError, TicketNotEditableError
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import Role, User
from app.schemas.ticket import TicketCreate
from app.services.ticket import TicketService
from tests.factories import make_ticket, make_user


@dataclass
class World:
    session: AsyncSession
    creator: User  # role user, owns `ticket`
    stranger: User  # role user, unrelated
    agent: User
    admin: User
    ticket: Ticket
    service: TicketService


@pytest.fixture
async def world(db_session: AsyncSession) -> World:
    creator, stranger = make_user(), make_user()
    agent, admin = make_user(role=Role.AGENT), make_user(role=Role.ADMIN)
    db_session.add_all([creator, stranger, agent, admin])
    await db_session.flush()
    ticket = make_ticket(creator=creator)
    db_session.add(ticket)
    await db_session.flush()
    return World(db_session, creator, stranger, agent, admin, ticket, TicketService(db_session))


def _actor(user: User) -> Actor:
    return Actor(id=user.id, role=user.role)


# (who, expected outcome for view and for edit) on a ticket created by `creator`.
# "ok" = allowed, 404 = invisible, 403 = visible but forbidden.
VIEW_EDIT_MATRIX = [
    ("creator", "ok", "ok"),
    ("stranger", "404", "404"),
    ("agent", "ok", "ok"),
    ("admin", "ok", "ok"),
]


@pytest.mark.parametrize(("who", "view", "edit"), VIEW_EDIT_MATRIX)
async def test_view_and_edit_matrix(world: World, who: str, view: str, edit: str) -> None:
    actor = _actor(getattr(world, who))

    async def _view() -> None:
        assert (await world.service.get(actor, world.ticket.id)).id == world.ticket.id

    async def _edit() -> None:
        updated = await world.service.update(
            actor, world.ticket.id, {"priority": TicketPriority.HIGH}
        )
        assert updated.priority is TicketPriority.HIGH

    for action, expected in ((_view, view), (_edit, edit)):
        if expected == "ok":
            await action()
        else:
            error = NotFoundError if expected == "404" else ForbiddenError
            with pytest.raises(error):
                await action()


async def test_not_found_message_is_the_same_for_missing_and_invisible(world: World) -> None:
    for ticket_id in (world.ticket.id, uuid.uuid4()):
        with pytest.raises(NotFoundError, match="Ticket not found"):
            await world.service.get(_actor(world.stranger), ticket_id)


async def test_user_assigned_to_a_ticket_sees_it_but_cannot_edit_it(world: World) -> None:
    # Assignees are normally agents/admins, but a role can change after assignment.
    world.ticket.assignee_id = world.stranger.id
    await world.session.flush()
    actor = _actor(world.stranger)
    assert (await world.service.get(actor, world.ticket.id)).id == world.ticket.id
    with pytest.raises(ForbiddenError):
        await world.service.update(actor, world.ticket.id, {"title": "New title"})


async def test_create_takes_creator_from_actor_and_starts_open_and_unassigned(
    world: World,
) -> None:
    data = TicketCreate(title="Broken login", description="Cannot log in since Monday.")
    ticket = await world.service.create(_actor(world.stranger), data)
    assert ticket.creator_id == world.stranger.id
    assert ticket.status is TicketStatus.OPEN
    assert ticket.assignee_id is None
    assert ticket.priority is TicketPriority.MEDIUM


async def test_update_changes_only_the_given_fields(world: World) -> None:
    original_description = world.ticket.description
    updated = await world.service.update(
        _actor(world.creator), world.ticket.id, {"title": "Renamed ticket"}
    )
    assert updated.title == "Renamed ticket"
    assert updated.description == original_description


@pytest.mark.parametrize("status", [TicketStatus.CLOSED, TicketStatus.CANCELLED])
@pytest.mark.parametrize("who", ["creator", "agent", "admin"])
async def test_terminal_tickets_reject_edits(world: World, status: TicketStatus, who: str) -> None:
    world.ticket.status = status
    await world.session.flush()
    with pytest.raises(TicketNotEditableError):
        await world.service.update(_actor(getattr(world, who)), world.ticket.id, {"title": "Nope"})


@pytest.mark.parametrize(
    "status", [TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED]
)
async def test_non_terminal_tickets_are_editable(world: World, status: TicketStatus) -> None:
    world.ticket.status = status
    await world.session.flush()
    updated = await world.service.update(_actor(world.agent), world.ticket.id, {"title": "Fine"})
    assert updated.title == "Fine"


# --- assignment -------------------------------------------------------------------------------

ASSIGN_MATRIX = [
    # (actor, assignee, expected)
    ("agent", "agent", "ok"),
    ("agent", "admin", "ok"),
    ("admin", "agent", "ok"),
    ("admin", "admin", "ok"),
    ("agent", "stranger", "403"),  # assignee has role user
    ("admin", "creator", "403"),
    ("creator", "agent", "403"),  # a user may not assign, even on their own ticket
    ("stranger", "agent", "403"),
]


@pytest.mark.parametrize(("who", "assignee", "expected"), ASSIGN_MATRIX)
async def test_assign_matrix(world: World, who: str, assignee: str, expected: str) -> None:
    target = getattr(world, assignee)
    if expected == "ok":
        ticket = await world.service.assign(_actor(getattr(world, who)), world.ticket.id, target.id)
        assert ticket.assignee_id == target.id
    else:
        with pytest.raises(ForbiddenError):
            await world.service.assign(_actor(getattr(world, who)), world.ticket.id, target.id)
        assert world.ticket.assignee_id is None


async def test_assign_unknown_user_is_404(world: World) -> None:
    with pytest.raises(NotFoundError, match="Assignee not found"):
        await world.service.assign(_actor(world.agent), world.ticket.id, uuid.uuid4())


async def test_assign_deactivated_agent_is_404(world: World) -> None:
    gone = make_user(role=Role.AGENT, is_active=False)
    world.session.add(gone)
    await world.session.flush()
    with pytest.raises(NotFoundError, match="Assignee not found"):
        await world.service.assign(_actor(world.agent), world.ticket.id, gone.id)


async def test_unassign_with_none(world: World) -> None:
    await world.service.assign(_actor(world.agent), world.ticket.id, world.agent.id)
    ticket = await world.service.assign(_actor(world.admin), world.ticket.id, None)
    assert ticket.assignee_id is None


async def test_reassign_replaces_the_assignee(world: World) -> None:
    await world.service.assign(_actor(world.agent), world.ticket.id, world.agent.id)
    ticket = await world.service.assign(_actor(world.agent), world.ticket.id, world.admin.id)
    assert ticket.assignee_id == world.admin.id


async def test_assign_missing_ticket_is_404(world: World) -> None:
    with pytest.raises(NotFoundError, match="Ticket not found"):
        await world.service.assign(_actor(world.agent), uuid.uuid4(), world.agent.id)


@pytest.mark.parametrize("status", [TicketStatus.CLOSED, TicketStatus.CANCELLED])
async def test_assign_on_terminal_ticket_is_rejected(world: World, status: TicketStatus) -> None:
    world.ticket.status = status
    await world.session.flush()
    with pytest.raises(TicketNotEditableError):
        await world.service.assign(_actor(world.agent), world.ticket.id, world.agent.id)


async def test_assigned_user_gains_visibility_after_assignment(world: World) -> None:
    other_agent = make_user(role=Role.AGENT)
    world.session.add(other_agent)
    await world.session.flush()
    await world.service.assign(_actor(world.admin), world.ticket.id, other_agent.id)
    assert (await world.service.get(_actor(other_agent), world.ticket.id)).id == world.ticket.id
