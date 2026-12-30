import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import Select, func, select

from app.models.ticket import Ticket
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
    ) -> tuple[Sequence[Ticket], int]:
        """One page of tickets, newest first, plus the total matching the scope and filter.

        The scope (`participant_id`) is applied first, then the filters narrow within it.
        """
        base = self._scoped_and_filtered(select(Ticket), participant_id, ticket_filter)
        total = await self.session.scalar(select(func.count()).select_from(base.subquery()))
        stmt = (
            base.order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .limit(page.size)
            .offset(page.offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all(), total or 0

    @staticmethod
    def _scoped_and_filtered(
        stmt: Select[Any], participant_id: uuid.UUID | None, ticket_filter: TicketFilter
    ) -> Select[Any]:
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
