import uuid
from collections.abc import AsyncIterator, Sequence
from typing import Any, NamedTuple

from sqlalchemy import Select, func, select, true, tuple_

from app.models.comment import Comment
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.repositories.base import BaseRepository
from app.schemas.ticket_query import Page, TicketFilter

_LIKE_ESCAPE = "\\"


def escape_like(term: str) -> str:
    """Make `%`, `_` and the escape character match literally inside an ILIKE pattern."""
    return (
        term.replace(_LIKE_ESCAPE, _LIKE_ESCAPE * 2)
        .replace("%", f"{_LIKE_ESCAPE}%")
        .replace("_", f"{_LIKE_ESCAPE}_")
    )


class TicketRow(NamedTuple):
    """A ticket with its comment count, loaded in the same query as the list (no N+1)."""

    ticket: Ticket
    comment_count: int


class TicketRepository(BaseRepository[Ticket]):
    model = Ticket

    async def get_in_scope(
        self, ticket_id: uuid.UUID, *, participant_id: uuid.UUID | None = None
    ) -> Ticket | None:
        """Fetch a ticket. With `participant_id`, only if that user created or is assigned it.

        The repository applies the scope it is given; deciding who gets which scope is the
        service's job.
        """
        stmt = select(Ticket).where(Ticket.id == ticket_id)
        if participant_id is not None:
            stmt = stmt.where(
                (Ticket.creator_id == participant_id) | (Ticket.assignee_id == participant_id)
            )
        return await self.session.scalar(stmt)

    async def list(  # type: ignore[override]  # narrower, query-object signature than the base list
        self,
        *,
        participant_id: uuid.UUID | None,
        ticket_filter: TicketFilter,
        page: Page,
    ) -> tuple[Sequence[TicketRow], int]:
        """One page of tickets, newest first, plus the total matching the scope and filter.

        The scope (`participant_id`) is applied first, then the filters narrow within it.
        """
        base = self._scoped_and_filtered(select(Ticket), participant_id, ticket_filter)
        total = await self.session.scalar(select(func.count()).select_from(base.subquery()))
        # Correlated scalar subquery: one statement regardless of page size.
        comment_count = (
            select(func.count(Comment.id))
            .where(Comment.ticket_id == Ticket.id)
            .correlate(Ticket)
            .scalar_subquery()
        )
        stmt = (
            base.add_columns(comment_count)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .limit(page.size)
            .offset(page.offset)
        )
        result = await self.session.execute(stmt)
        items = [TicketRow(row[0], row[1]) for row in result.all()]
        return items, total or 0

    async def stream(
        self,
        *,
        creator_id: uuid.UUID,
        ticket_filter: TicketFilter,
        batch_size: int,
        max_rows: int,
        statement_timeout_ms: int,
    ) -> AsyncIterator[Sequence[Ticket]]:
        """Tickets created by `creator_id`, newest first, in keyset batches (no OFFSET, no cursor).

        Each batch is its own short query and is detached from the session afterwards, so
        memory stays at one batch however large the export is. Stops after `max_rows`.
        """
        # Parameters can't be bound in SET, so use set_config(..., is_local=true).
        await self.session.execute(
            select(func.set_config("statement_timeout", str(statement_timeout_ms), True))
        )
        base = self._scoped_and_filtered(
            select(Ticket), None, ticket_filter, creator_id=creator_id
        ).order_by(Ticket.created_at.desc(), Ticket.id.desc())
        last: Ticket | None = None
        remaining = max_rows
        while remaining > 0:
            stmt = base.limit(min(batch_size, remaining))
            if last is not None:
                stmt = stmt.where(
                    tuple_(Ticket.created_at, Ticket.id) < tuple_(last.created_at, last.id)
                )
            batch = (await self.session.scalars(stmt)).all()
            if not batch:
                return
            self.session.expunge_all()
            yield batch
            if len(batch) < batch_size:
                return
            last = batch[-1]
            remaining -= len(batch)

    async def comment_count(self, ticket_id: uuid.UUID) -> int:
        count = await self.session.scalar(
            select(func.count(Comment.id)).where(Comment.ticket_id == ticket_id)
        )
        return count or 0

    async def count_by_status_and_priority(
        self, *, participant_id: uuid.UUID | None
    ) -> tuple[dict[TicketStatus, int], dict[TicketPriority, int]]:
        """Counts per status and per priority within the scope: one GROUP BY query each."""
        visible = (
            (Ticket.creator_id == participant_id) | (Ticket.assignee_id == participant_id)
            if participant_id is not None
            else true()
        )
        status_rows = await self.session.execute(
            select(Ticket.status, func.count()).where(visible).group_by(Ticket.status)
        )
        priority_rows = await self.session.execute(
            select(Ticket.priority, func.count()).where(visible).group_by(Ticket.priority)
        )
        by_status = {row[0]: row[1] for row in status_rows}
        by_priority = {row[0]: row[1] for row in priority_rows}
        return by_status, by_priority

    @staticmethod
    def _scoped_and_filtered(
        stmt: Select[Any],
        participant_id: uuid.UUID | None,
        ticket_filter: TicketFilter,
        *,
        creator_id: uuid.UUID | None = None,
    ) -> Select[Any]:
        if creator_id is not None:
            stmt = stmt.where(Ticket.creator_id == creator_id)
        if participant_id is not None:
            stmt = stmt.where(
                (Ticket.creator_id == participant_id) | (Ticket.assignee_id == participant_id)
            )
        if ticket_filter.statuses:
            stmt = stmt.where(Ticket.status.in_(ticket_filter.statuses))
        if ticket_filter.priorities:
            stmt = stmt.where(Ticket.priority.in_(ticket_filter.priorities))
        if ticket_filter.search:
            pattern = f"%{escape_like(ticket_filter.search)}%"
            stmt = stmt.where(
                Ticket.title.ilike(pattern, escape=_LIKE_ESCAPE)
                | Ticket.description.ilike(pattern, escape=_LIKE_ESCAPE)
            )
        return stmt
