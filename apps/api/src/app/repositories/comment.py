import uuid
from typing import NamedTuple

from sqlalchemy import func, select

from app.models.comment import Comment
from app.models.user import Role, User
from app.repositories.base import BaseRepository
from app.schemas.ticket_query import Page


class CommentRow(NamedTuple):
    """A comment with its author's display fields, loaded in the same query (no N+1)."""

    comment: Comment
    author_name: str
    author_role: Role


class CommentRepository(BaseRepository[Comment]):
    model = Comment

    async def get_with_author(self, comment_id: uuid.UUID) -> CommentRow:
        stmt = (
            select(Comment, User.full_name, User.role)
            .join(User, User.id == Comment.author_id)
            .where(Comment.id == comment_id)
        )
        row = (await self.session.execute(stmt)).one()
        return CommentRow(row[0], row[1], row[2])

    async def list_for_ticket(
        self, ticket_id: uuid.UUID, page: Page
    ) -> tuple[list[CommentRow], int]:
        """One page of a ticket's comments, oldest first, plus the total."""
        total = await self.session.scalar(
            select(func.count()).select_from(Comment).where(Comment.ticket_id == ticket_id)
        )
        stmt = (
            select(Comment, User.full_name, User.role)
            .join(User, User.id == Comment.author_id)
            .where(Comment.ticket_id == ticket_id)
            .order_by(Comment.created_at, Comment.id)
            .limit(page.size)
            .offset(page.offset)
        )
        rows = (await self.session.execute(stmt)).all()
        return [CommentRow(r[0], r[1], r[2]) for r in rows], total or 0
