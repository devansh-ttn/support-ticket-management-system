import uuid

from sqlalchemy import select

from app.models.ticket import Ticket
from app.repositories.base import BaseRepository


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
