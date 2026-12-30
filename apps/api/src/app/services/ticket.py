import uuid
from collections.abc import AsyncIterator, Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.csv_writer import BOM, encode_rows
from app.core.errors import (
    ForbiddenError,
    InvalidStatusTransitionError,
    NotFoundError,
    TicketNotEditableError,
)
from app.domain.ticket_state import allowed_next, can_transition
from app.models.ticket import TERMINAL_STATUSES, Ticket, TicketPriority, TicketStatus
from app.models.user import Role
from app.repositories.ticket import TicketRepository, TicketRow
from app.repositories.user import UserRepository
from app.schemas.ticket import TicketCreate, TicketStats
from app.schemas.ticket_query import Page, TicketFilter
from app.services.permissions import ensure_admin, ensure_staff

TICKET_NOT_FOUND = "Ticket not found"
ASSIGNABLE_ROLES = (Role.AGENT, Role.ADMIN)


EXPORT_BATCH_SIZE = 1000
EXPORT_COLUMNS = ("ID", "Title", "Description", "Status", "Priority", "Created At", "Updated At")


def _export_row(ticket: Ticket) -> tuple[str, ...]:
    return (
        str(ticket.id),
        ticket.title,
        ticket.description,
        ticket.status.value,
        ticket.priority.value,
        ticket.created_at.isoformat(),
        ticket.updated_at.isoformat(),
    )


def visibility_scope(actor: Actor) -> uuid.UUID | None:
    """Users see tickets they created or are assigned to (their id); staff see all (None)."""
    return actor.id if actor.role is Role.USER else None


class TicketService:
    def __init__(self, session: AsyncSession) -> None:
        self.tickets = TicketRepository(session)
        self.users = UserRepository(session)

    async def create(self, actor: Actor, data: TicketCreate) -> Ticket:
        ticket = Ticket(
            title=data.title,
            description=data.description,
            priority=data.priority,
            creator_id=actor.id,
        )
        return await self.tickets.add(ticket)

    async def get(self, actor: Actor, ticket_id: uuid.UUID) -> Ticket:
        """Invisible and missing tickets look the same: 404, never 403 (no leak)."""
        ticket = await self.tickets.get_in_scope(ticket_id, participant_id=visibility_scope(actor))
        if ticket is None:
            raise NotFoundError(TICKET_NOT_FOUND)
        return ticket

    async def comment_count(self, ticket_id: uuid.UUID) -> int:
        """Call only for a ticket the actor can already see (it came from `get`)."""
        return await self.tickets.comment_count(ticket_id)

    async def list(
        self, actor: Actor, ticket_filter: TicketFilter, page: Page
    ) -> tuple[Sequence[TicketRow], int]:
        """Visibility scope comes from the actor first; filters only narrow within it."""
        return await self.tickets.list(
            participant_id=visibility_scope(actor), ticket_filter=ticket_filter, page=page
        )

    async def export_csv(
        self,
        actor: Actor,
        ticket_filter: TicketFilter,
        *,
        batch_size: int = EXPORT_BATCH_SIZE,
        max_rows: int,
        statement_timeout_ms: int,
    ) -> AsyncIterator[str]:
        """CSV text chunks of the tickets the actor **created** (every role, FR-23).

        Deliberately narrower than the visibility scope: assigned-only tickets are excluded.
        The first chunk is the BOM, the header and the first batch, so a database error
        surfaces before the response starts and can still use the error envelope.
        """
        batches = self.tickets.stream(
            creator_id=actor.id,
            ticket_filter=ticket_filter,
            batch_size=batch_size,
            max_rows=max_rows,
            statement_timeout_ms=statement_timeout_ms,
        )
        head = BOM + encode_rows([EXPORT_COLUMNS], guard=False)
        async for batch in batches:
            yield head + encode_rows(_export_row(t) for t in batch)
            head = ""
        if head:  # no tickets: a valid file with the header only
            yield head

    async def stats(self, actor: Actor) -> TicketStats:
        """Totals and breakdowns over the actor's visibility scope (FR-22)."""
        by_status, by_priority = await self.tickets.count_by_status_and_priority(
            participant_id=visibility_scope(actor)
        )
        return TicketStats(
            total=sum(by_status.values()),
            by_status={status: by_status.get(status, 0) for status in TicketStatus},
            by_priority={priority: by_priority.get(priority, 0) for priority in TicketPriority},
        )

    async def update(self, actor: Actor, ticket_id: uuid.UUID, changes: dict[str, Any]) -> Ticket:
        ticket = await self.get(actor, ticket_id)
        # A user may be able to see a ticket (assigned) without being allowed to edit it.
        if actor.role is Role.USER and ticket.creator_id != actor.id:
            raise ForbiddenError
        self._ensure_editable(ticket)
        for field, value in changes.items():
            setattr(ticket, field, value)
        await self.tickets.session.flush()
        await self.tickets.session.refresh(ticket)
        return ticket

    async def assign(
        self, actor: Actor, ticket_id: uuid.UUID, assignee_id: uuid.UUID | None
    ) -> Ticket:
        """Assign, reassign or (with None) unassign. Staff only (FR-18, FR-19)."""
        ensure_staff(actor)
        ticket = await self.get(actor, ticket_id)
        self._ensure_editable(ticket)
        if assignee_id is not None:
            assignee = await self.users.get(assignee_id)
            if assignee is None or not assignee.is_active:
                raise NotFoundError("Assignee not found")
            if assignee.role not in ASSIGNABLE_ROLES:
                raise ForbiddenError("Tickets can only be assigned to agents or admins")
        ticket.assignee_id = assignee_id
        await self.tickets.session.flush()
        await self.tickets.session.refresh(ticket)
        return ticket

    async def change_status(
        self, actor: Actor, ticket_id: uuid.UUID, target: TicketStatus
    ) -> Ticket:
        """The only path that writes `status` (FR-15..17). Staff only; the table decides."""
        ticket = await self.get(actor, ticket_id)  # invisible -> 404 before any role check
        ensure_staff(actor)
        if target is ticket.status:
            return ticket  # same-status is an accepted no-op
        if not can_transition(ticket.status, target):
            raise InvalidStatusTransitionError(
                details={
                    "from": ticket.status.value,
                    "to": target.value,
                    "allowed": [s.value for s in allowed_next(ticket.status)],
                }
            )
        ticket.status = target
        await self.tickets.session.flush()
        await self.tickets.session.refresh(ticket)
        return ticket

    async def delete(self, actor: Actor, ticket_id: uuid.UUID) -> None:
        """Hard delete, comments cascade. Admin only; allowed on terminal tickets too."""
        ticket = await self.get(actor, ticket_id)
        ensure_admin(actor)
        await self.tickets.delete(ticket)

    @staticmethod
    def _ensure_editable(ticket: Ticket) -> None:
        if ticket.status in TERMINAL_STATUSES:
            raise TicketNotEditableError
