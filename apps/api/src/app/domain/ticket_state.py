"""The ticket status state machine. Pure and table-driven: no I/O, no framework imports.

This is the only place that says which status moves are legal (FR-16). Services call it;
nothing else decides.
"""

from collections.abc import Mapping

from app.models.ticket import TicketStatus

TRANSITIONS: Mapping[TicketStatus, tuple[TicketStatus, ...]] = {
    TicketStatus.OPEN: (TicketStatus.IN_PROGRESS, TicketStatus.CANCELLED),
    TicketStatus.IN_PROGRESS: (TicketStatus.RESOLVED, TicketStatus.CANCELLED),
    TicketStatus.RESOLVED: (TicketStatus.CLOSED, TicketStatus.CANCELLED),
    TicketStatus.CLOSED: (),
    TicketStatus.CANCELLED: (),
}


def allowed_next(status: TicketStatus) -> tuple[TicketStatus, ...]:
    return TRANSITIONS[status]


def can_transition(current: TicketStatus, target: TicketStatus) -> bool:
    return target in TRANSITIONS[current]
