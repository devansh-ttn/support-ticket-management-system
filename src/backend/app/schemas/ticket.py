"""Pydantic schemas for ticket create, update, status, and read payloads."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import TicketPriority, TicketStatus
from app.schemas.comment import CommentRead
from app.schemas.user import UserRead


class TicketCreate(BaseModel):
    """Payload for creating a new support ticket.

    ``created_by_id`` is taken from the JWT principal, not the request body.
    """

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    priority: TicketPriority = TicketPriority.MEDIUM
    assigned_to_id: uuid.UUID | None = None

    @field_validator("title", "description")
    @classmethod
    def strip_nonempty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class TicketUpdate(BaseModel):
    """Partial update for mutable ticket fields (status excluded)."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    priority: TicketPriority | None = None
    assigned_to_id: uuid.UUID | None = None

    @field_validator("title", "description")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class TicketStatusUpdate(BaseModel):
    """Payload for a state-machine status transition."""

    status: TicketStatus


class TicketSummary(BaseModel):
    """Ticket list item without nested comments (keeps list payloads light)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    priority: TicketPriority
    status: TicketStatus
    assigned_to_id: uuid.UUID | None
    created_by_id: uuid.UUID
    assigned_to: UserRead | None = None
    created_by: UserRead
    created_at: datetime
    updated_at: datetime


class TicketRead(TicketSummary):
    """Ticket detail resource including ordered comments."""

    comments: list[CommentRead] = Field(default_factory=list)


class TicketListResponse(BaseModel):
    """Paginated ticket list envelope."""

    items: list[TicketSummary]
    total: int
    skip: int
    limit: int
