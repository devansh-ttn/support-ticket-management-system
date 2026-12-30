"""Query objects for listing tickets: what the HTTP layer parses and the repository consumes."""

import math
from dataclasses import dataclass
from enum import StrEnum

from litestar.exceptions import ValidationException

from app.models.ticket import TicketPriority, TicketStatus

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 100
MAX_SEARCH_LENGTH = 100


@dataclass(frozen=True)
class Page:
    number: int = 1
    size: int = DEFAULT_PAGE_SIZE

    @property
    def offset(self) -> int:
        return (self.number - 1) * self.size

    def total_pages(self, total: int) -> int:
        return math.ceil(total / self.size)


@dataclass(frozen=True)
class TicketFilter:
    search: str | None = None
    statuses: tuple[TicketStatus, ...] = ()
    priorities: tuple[TicketPriority, ...] = ()


def _parse_enum[E: StrEnum](
    field: str, raw: list[str] | None, enum_cls: type[E], errors: list[dict[str, str]]
) -> tuple[E, ...]:
    """Accept repeated (`?status=a&status=b`) and comma-separated (`?status=a,b`) values."""
    values: list[E] = []
    for part in (piece.strip() for item in raw or [] for piece in item.split(",")):
        if not part:
            continue
        try:
            value = enum_cls(part)
        except ValueError:
            allowed = ", ".join(m.value for m in enum_cls)
            errors.append({"key": field, "message": f"Must be one of: {allowed}"})
            continue
        if value not in values:
            values.append(value)
    return tuple(values)


def parse_ticket_query(
    *,
    page: int,
    page_size: int,
    search: str | None,
    status: list[str] | None,
    priority: list[str] | None,
) -> tuple[TicketFilter, Page]:
    """Build the query objects. `pageSize` above the cap is clamped, not rejected (FR-20)."""
    errors: list[dict[str, str]] = []
    statuses = _parse_enum("status", status, TicketStatus, errors)
    priorities = _parse_enum("priority", priority, TicketPriority, errors)
    term = search.strip() if search else None
    if term and len(term) > MAX_SEARCH_LENGTH:
        errors.append({"key": "search", "message": f"At most {MAX_SEARCH_LENGTH} characters"})
    if errors:
        raise ValidationException(extra=errors)
    return (
        TicketFilter(search=term or None, statuses=statuses, priorities=priorities),
        Page(number=page, size=min(page_size, MAX_PAGE_SIZE)),
    )
