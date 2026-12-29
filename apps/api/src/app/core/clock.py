from datetime import UTC, datetime


def utcnow() -> datetime:
    """Single source of 'now', so tests can pin the clock."""
    return datetime.now(UTC)
