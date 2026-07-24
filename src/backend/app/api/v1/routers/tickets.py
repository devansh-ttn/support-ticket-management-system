"""Ticket CRUD, status transition, and CSV export endpoints."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.exceptions import AppError
from app.db.session import get_db
from app.models.enums import TicketPriority, TicketStatus
from app.models.user import User
from app.schemas.ticket import (
    TicketCreate,
    TicketListResponse,
    TicketRead,
    TicketStatusUpdate,
    TicketSummary,
    TicketUpdate,
)
from app.services import tickets as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketRead, status_code=201)
async def create_ticket(
    payload: TicketCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TicketRead:
    """Create a ticket in OPEN status authored by the JWT user."""
    ticket = await ticket_service.create_ticket(
        db,
        payload,
        created_by_id=current_user.id,
    )
    return TicketRead.model_validate(ticket)


@router.get("", response_model=TicketListResponse)
async def list_tickets(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    status: TicketStatus | None = Query(default=None),
    priority: TicketPriority | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1),
    created_by_id: uuid.UUID | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> TicketListResponse:
    """List tickets; non-staff users are scoped to their own creations."""
    owner_filter = created_by_id
    if not ticket_service.is_staff(current_user):
        owner_filter = current_user.id
    items, total = await ticket_service.list_tickets(
        db,
        status=status,
        priority=priority,
        search=search,
        created_by_id=owner_filter,
        skip=skip,
        limit=limit,
    )
    return TicketListResponse(
        items=[TicketSummary.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/export/csv")
async def export_tickets_csv(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> StreamingResponse:
    """Export tickets created by the authenticated user as CSV."""
    csv_body = await ticket_service.export_tickets_csv(db, current_user.id)

    def iter_csv() -> Iterator[str]:
        yield csv_body

    headers = {"Content-Disposition": 'attachment; filename="tickets-export.csv"'}
    return StreamingResponse(
        iter_csv(),
        media_type="text/csv; charset=utf-8",
        headers=headers,
    )


@router.get("/{ticket_id}", response_model=TicketRead)
async def get_ticket(
    ticket_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TicketRead:
    """Return a single ticket when the principal is allowed to view it."""
    ticket = await ticket_service.get_ticket_or_404(db, ticket_id)
    ticket_service.ensure_ticket_visible(current_user, ticket)
    return TicketRead.model_validate(ticket)


@router.patch("/{ticket_id}", response_model=TicketRead)
async def update_ticket(
    ticket_id: uuid.UUID,
    payload: TicketUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TicketRead:
    """Update mutable ticket fields without changing status."""
    ticket = await ticket_service.get_ticket_or_404(db, ticket_id)
    ticket_service.ensure_ticket_visible(current_user, ticket)
    ticket = await ticket_service.update_ticket(db, ticket_id, payload)
    return TicketRead.model_validate(ticket)


@router.patch("/{ticket_id}/status", response_model=TicketRead)
async def update_ticket_status(
    ticket_id: uuid.UUID,
    payload: TicketStatusUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TicketRead:
    """Apply a validated state-machine status transition when authorized."""
    ticket = await ticket_service.get_ticket_or_404(db, ticket_id)
    if not ticket_service.can_change_status(current_user, ticket):
        raise AppError(
            "Not allowed to change ticket status",
            status_code=403,
            code="FORBIDDEN",
        )
    ticket = await ticket_service.update_ticket_status(db, ticket_id, payload.status)
    return TicketRead.model_validate(ticket)
