"""Domain enumerations persisted as PostgreSQL ENUM types."""

from __future__ import annotations

import enum


class UserRole(str, enum.Enum):
    """RBAC roles for authenticated users."""

    ADMIN = "ADMIN"
    AGENT = "AGENT"
    USER = "USER"


class TicketPriority(str, enum.Enum):
    """Ticket urgency levels."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class TicketStatus(str, enum.Enum):
    """Ticket lifecycle statuses."""

    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"
