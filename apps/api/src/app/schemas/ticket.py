import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator
from pydantic.alias_generators import to_camel

from app.core.actor import Actor
from app.domain.ticket_state import allowed_next
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import Role

# Trimmed before the length check, so whitespace-only input is rejected as too short.
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=10, max_length=5000)
]


class CamelModel(BaseModel):
    """Camel-case JSON over snake_case Python. Unknown body fields are rejected."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class TicketCreate(CamelModel):
    # No `creatorId`, `status` or `assignedToId`: the creator comes from the token (FR-9).
    title: Title
    description: Description
    priority: TicketPriority = TicketPriority.MEDIUM


class TicketUpdate(CamelModel):
    """Partial update. Status and assignment have their own paths."""

    title: Title | None = None
    description: Description | None = None
    priority: TicketPriority | None = None

    @model_validator(mode="after")
    def _reject_nulls_and_empty(self) -> "TicketUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for name in self.model_fields_set:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self

    def changes(self) -> dict[str, Any]:
        return self.model_dump(exclude_unset=True)


class AssigneeUpdate(CamelModel):
    """`assignedToId: null` unassigns. The key itself is required."""

    assigned_to_id: uuid.UUID | None


class StatusUpdate(CamelModel):
    status: TicketStatus


class TicketOut(CamelModel):
    id: uuid.UUID
    title: str
    description: str
    priority: TicketPriority
    status: TicketStatus
    creator_id: uuid.UUID
    assigned_to_id: uuid.UUID | None
    comment_count: int
    # Next statuses this caller may move the ticket to: empty for users and terminal tickets.
    allowed_transitions: list[TicketStatus]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_ticket(cls, ticket: Ticket, actor: Actor, comment_count: int = 0) -> "TicketOut":
        return cls(
            id=ticket.id,
            title=ticket.title,
            description=ticket.description,
            priority=ticket.priority,
            status=ticket.status,
            creator_id=ticket.creator_id,
            assigned_to_id=ticket.assignee_id,
            comment_count=comment_count,
            allowed_transitions=[]
            if actor.role is Role.USER
            else list(allowed_next(ticket.status)),
            created_at=ticket.created_at,
            updated_at=ticket.updated_at,
        )


class TicketStats(CamelModel):
    """Counts over the caller's visible tickets. Every status and priority key is present."""

    total: int
    by_status: dict[TicketStatus, int]
    by_priority: dict[TicketPriority, int]
