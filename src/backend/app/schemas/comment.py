"""Pydantic schemas for ticket comments."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import UserRead


class CommentCreate(BaseModel):
    """Payload for appending a comment to a ticket.

    ``created_by_id`` is taken from the JWT principal, not the request body.
    """

    message: str = Field(min_length=1)

    @field_validator("message")
    @classmethod
    def strip_nonempty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class CommentRead(BaseModel):
    """Comment resource with author summary."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_id: uuid.UUID
    message: str
    created_by_id: uuid.UUID
    created_by: UserRead
    created_at: datetime
