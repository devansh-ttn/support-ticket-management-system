import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.models.comment import Comment
from app.repositories.comment import CommentRepository, CommentRow
from app.schemas.comment import CommentCreate
from app.schemas.ticket_query import Page
from app.services.ticket import TicketService


class CommentService:
    def __init__(self, session: AsyncSession) -> None:
        self.comments = CommentRepository(session)
        self.tickets = TicketService(session)

    async def list(
        self, actor: Actor, ticket_id: uuid.UUID, page: Page
    ) -> tuple[list[CommentRow], int]:
        # Visibility comes from the ticket: invisible or missing is a 404 (no leak).
        await self.tickets.get(actor, ticket_id)
        return await self.comments.list_for_ticket(ticket_id, page)

    async def add(self, actor: Actor, ticket_id: uuid.UUID, data: CommentCreate) -> CommentRow:
        """Terminal tickets accept comments too: FR-14 restricts ticket edits only."""
        ticket = await self.tickets.get(actor, ticket_id)
        comment = await self.comments.add(
            Comment(ticket_id=ticket.id, author_id=actor.id, body=data.body)
        )
        return await self.comments.get_with_author(comment.id)
