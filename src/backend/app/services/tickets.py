"""Ticket query, mutation, and CSV export helpers."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import UTC, datetime

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppError, NotFoundError
from app.models.comment import Comment
from app.models.enums import TicketPriority, TicketStatus, UserRole
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.ticket import TicketCreate, TicketUpdate
from app.services.state_machine import validate_status_transition
from app.services.users import get_user_or_404

_LIST_LOAD_OPTIONS = (
    selectinload(Ticket.created_by),
    selectinload(Ticket.assigned_to),
)
_DETAIL_LOAD_OPTIONS = (
    *_LIST_LOAD_OPTIONS,
    selectinload(Ticket.comments).selectinload(Comment.created_by),
)


def _list_ticket_query() -> Select[tuple[Ticket]]:
    return select(Ticket).options(*_LIST_LOAD_OPTIONS)


def _detail_ticket_query() -> Select[tuple[Ticket]]:
    return select(Ticket).options(*_DETAIL_LOAD_OPTIONS)


def _escape_ilike(term: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _csv_safe(value: str) -> str:
    """Neutralize spreadsheet formula injection for CSV cell values."""
    if value and value[0] in {"=", "+", "-", "@", "\t", "\r"}:
        return f"'{value}"
    return value


async def get_ticket_or_404(session: AsyncSession, ticket_id: uuid.UUID) -> Ticket:
    """Return a ticket with relations or raise NotFoundError."""
    result = await session.execute(_detail_ticket_query().where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if ticket is None:
        raise NotFoundError(f"Ticket {ticket_id} not found")
    return ticket


def is_staff(user: User) -> bool:
    """Return True for ADMIN or AGENT principals."""
    return user.role in {UserRole.ADMIN, UserRole.AGENT}


def can_change_status(user: User, ticket: Ticket) -> bool:
    """ADMIN/AGENT or the ticket creator may request a status transition."""
    return is_staff(user) or ticket.created_by_id == user.id


def ensure_ticket_visible(user: User, ticket: Ticket) -> None:
    """Raise 403 when a non-staff user accesses another user's ticket."""
    if is_staff(user) or ticket.created_by_id == user.id:
        return
    raise AppError("Not allowed to access this ticket", status_code=403, code="FORBIDDEN")


async def create_ticket(
    session: AsyncSession,
    payload: TicketCreate,
    *,
    created_by_id: uuid.UUID,
) -> Ticket:
    """Persist a new OPEN ticket authored by ``created_by_id``."""
    await get_user_or_404(session, created_by_id)
    if payload.assigned_to_id is not None:
        await get_user_or_404(session, payload.assigned_to_id)

    ticket = Ticket(
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        created_by_id=created_by_id,
        assigned_to_id=payload.assigned_to_id,
    )
    session.add(ticket)
    await session.flush()
    return await get_ticket_or_404(session, ticket.id)


def _apply_filters(
    stmt: Select[tuple[Ticket]],
    *,
    status: TicketStatus | None,
    priority: TicketPriority | None,
    search: str | None,
    created_by_id: uuid.UUID | None,
) -> Select[tuple[Ticket]]:
    if status is not None:
        stmt = stmt.where(Ticket.status == status)
    if priority is not None:
        stmt = stmt.where(Ticket.priority == priority)
    if created_by_id is not None:
        stmt = stmt.where(Ticket.created_by_id == created_by_id)
    term = (search or "").strip()
    if term:
        pattern = f"%{_escape_ilike(term)}%"
        stmt = stmt.where(
            or_(
                Ticket.title.ilike(pattern, escape="\\"),
                Ticket.description.ilike(pattern, escape="\\"),
            )
        )
    return stmt


async def list_tickets(
    session: AsyncSession,
    *,
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
    search: str | None = None,
    created_by_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 50,
) -> tuple[list[Ticket], int]:
    """Return filtered tickets and total matching count."""
    filters = {
        "status": status,
        "priority": priority,
        "search": search,
        "created_by_id": created_by_id,
    }
    count_stmt = _apply_filters(select(func.count()).select_from(Ticket), **filters)
    total = int((await session.execute(count_stmt)).scalar_one())

    stmt = _apply_filters(_list_ticket_query(), **filters)
    stmt = stmt.order_by(Ticket.created_at.desc()).offset(skip).limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().unique().all()), total


async def update_ticket(
    session: AsyncSession,
    ticket_id: uuid.UUID,
    payload: TicketUpdate,
) -> Ticket:
    """Apply a partial field update; status is never changed here."""
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise AppError("At least one field must be provided", status_code=400)

    if "assigned_to_id" in data and data["assigned_to_id"] is not None:
        await get_user_or_404(session, data["assigned_to_id"])

    ticket = await get_ticket_or_404(session, ticket_id)
    for field, value in data.items():
        setattr(ticket, field, value)
    ticket.updated_at = datetime.now(UTC)
    await session.flush()
    return await get_ticket_or_404(session, ticket.id)


async def update_ticket_status(
    session: AsyncSession,
    ticket_id: uuid.UUID,
    new_status: TicketStatus,
) -> Ticket:
    """Validate and apply a status transition, refreshing updated_at."""
    ticket = await get_ticket_or_404(session, ticket_id)
    validate_status_transition(ticket.status.value, new_status.value)
    ticket.status = new_status
    ticket.updated_at = datetime.now(UTC)
    await session.flush()
    return await get_ticket_or_404(session, ticket.id)


_CSV_FIELDS = [
    "id",
    "title",
    "description",
    "priority",
    "status",
    "assigned_to_id",
    "created_by_id",
    "created_at",
    "updated_at",
]


def _ticket_to_csv_row(ticket: Ticket) -> dict[str, str]:
    """Serialize one ticket into a CSV row dict."""
    return {
        "id": str(ticket.id),
        "title": _csv_safe(ticket.title),
        "description": _csv_safe(ticket.description),
        "priority": ticket.priority.value,
        "status": ticket.status.value,
        "assigned_to_id": str(ticket.assigned_to_id or ""),
        "created_by_id": str(ticket.created_by_id),
        "created_at": ticket.created_at.isoformat(),
        "updated_at": ticket.updated_at.isoformat(),
    }


def _render_tickets_csv(tickets: list[Ticket]) -> str:
    """Render tickets as a CSV document string."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_CSV_FIELDS)
    writer.writeheader()
    writer.writerows(_ticket_to_csv_row(ticket) for ticket in tickets)
    return buffer.getvalue()


async def export_tickets_csv(session: AsyncSession, created_by_id: uuid.UUID) -> str:
    """Build a CSV string of tickets created by the given user."""
    await get_user_or_404(session, created_by_id)
    stmt = (
        select(Ticket)
        .where(Ticket.created_by_id == created_by_id)
        .order_by(Ticket.created_at.desc())
    )
    tickets = list((await session.execute(stmt)).scalars().all())
    return _render_tickets_csv(tickets)
