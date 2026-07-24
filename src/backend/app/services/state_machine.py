"""Ticket status transition allow-list and validation."""

from __future__ import annotations

from app.core.exceptions import AppError

ALLOWED_TRANSITIONS: dict[str, list[str]] = {
    "OPEN": ["IN_PROGRESS", "CANCELLED"],
    "IN_PROGRESS": ["RESOLVED", "CANCELLED"],
    "RESOLVED": ["CLOSED"],
    "CLOSED": [],
    "CANCELLED": [],
}


def validate_status_transition(current_status: str, new_status: str) -> None:
    """Raise AppError 422 when `new_status` is not allowed from `current_status`."""
    allowed = ALLOWED_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise AppError(
            f"Invalid transition from {current_status} to {new_status}",
            status_code=422,
            code="INVALID_STATE_TRANSITION",
            errors=[{"from": current_status, "to": new_status, "allowed": allowed}],
        )
