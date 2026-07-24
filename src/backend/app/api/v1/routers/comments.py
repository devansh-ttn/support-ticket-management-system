"""Comment endpoints nested under tickets."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentRead
from app.services import comments as comment_service
from app.services import tickets as ticket_service

router = APIRouter(prefix="/tickets", tags=["comments"])


@router.post("/{ticket_id}/comments", response_model=CommentRead, status_code=201)
async def create_comment(
    ticket_id: uuid.UUID,
    payload: CommentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CommentRead:
    """Append a comment authored by the JWT user."""
    ticket = await ticket_service.get_ticket_or_404(db, ticket_id)
    ticket_service.ensure_ticket_visible(current_user, ticket)
    comment = await comment_service.create_comment(
        db,
        ticket_id,
        payload,
        created_by_id=current_user.id,
    )
    return CommentRead.model_validate(comment)


@router.get("/{ticket_id}/comments", response_model=list[CommentRead])
async def list_comments(
    ticket_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[CommentRead]:
    """List comments for a ticket in creation order."""
    ticket = await ticket_service.get_ticket_or_404(db, ticket_id)
    ticket_service.ensure_ticket_visible(current_user, ticket)
    comments = await comment_service.list_comments(db, ticket_id)
    return [CommentRead.model_validate(comment) for comment in comments]
