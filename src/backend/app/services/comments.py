"""Comment create and list helpers."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.comment import Comment
from app.schemas.comment import CommentCreate
from app.services.tickets import get_ticket_or_404
from app.services.users import get_user_or_404


async def create_comment(
    session: AsyncSession,
    ticket_id: uuid.UUID,
    payload: CommentCreate,
    *,
    created_by_id: uuid.UUID,
) -> Comment:
    """Append a comment to an existing ticket for ``created_by_id``."""
    await get_ticket_or_404(session, ticket_id)
    await get_user_or_404(session, created_by_id)

    comment = Comment(
        ticket_id=ticket_id,
        message=payload.message,
        created_by_id=created_by_id,
    )
    session.add(comment)
    await session.flush()
    return await get_comment_or_404(session, comment.id)


async def get_comment_or_404(session: AsyncSession, comment_id: uuid.UUID) -> Comment:
    """Return a comment with author relation loaded."""
    result = await session.execute(
        select(Comment)
        .options(selectinload(Comment.created_by))
        .where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()
    if comment is None:
        raise NotFoundError(f"Comment {comment_id} not found")
    return comment


async def list_comments(session: AsyncSession, ticket_id: uuid.UUID) -> list[Comment]:
    """Return comments for a ticket ordered by creation time."""
    await get_ticket_or_404(session, ticket_id)
    result = await session.execute(
        select(Comment)
        .options(selectinload(Comment.created_by))
        .where(Comment.ticket_id == ticket_id)
        .order_by(Comment.created_at.asc())
    )
    return list(result.scalars().all())
