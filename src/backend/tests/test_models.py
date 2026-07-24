"""Unit tests for Settings and ORM model contracts (persistence layer)."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import inspect


def test_settings_reads_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/ticket_db",
    )
    from app.core.config import get_settings

    get_settings.cache_clear()
    settings = get_settings()
    assert settings.database_url.startswith("postgresql+asyncpg://")
    assert "ticket_db" in settings.database_url
    get_settings.cache_clear()


def test_user_model_columns_and_tablename() -> None:
    from app.models.user import User

    mapper = inspect(User)
    columns = {c.key for c in mapper.columns}
    assert User.__tablename__ == "users"
    assert {"id", "name", "email", "role", "hashed_password", "is_active", "created_at"} <= columns
    assert mapper.get_property("created_tickets")
    assert mapper.get_property("assigned_tickets")
    assert mapper.get_property("comments")


def test_ticket_model_defaults_and_relationships() -> None:
    from app.models.enums import TicketPriority, TicketStatus
    from app.models.ticket import Ticket

    mapper = inspect(Ticket)
    columns = {c.key for c in mapper.columns}
    assert Ticket.__tablename__ == "tickets"
    assert {
        "id",
        "title",
        "description",
        "priority",
        "status",
        "assigned_to_id",
        "created_by_id",
        "created_at",
        "updated_at",
    } <= columns
    assert mapper.get_property("created_by")
    assert mapper.get_property("assigned_to")
    assert mapper.get_property("comments")

    ticket = Ticket(
        title="Sample",
        description="Desc",
        created_by_id=uuid.uuid4(),
    )
    assert ticket.status == TicketStatus.OPEN
    assert ticket.priority == TicketPriority.MEDIUM


def test_comment_model_relationships() -> None:
    from app.models.comment import Comment

    mapper = inspect(Comment)
    columns = {c.key for c in mapper.columns}
    assert Comment.__tablename__ == "comments"
    assert {"id", "ticket_id", "message", "created_by_id", "created_at"} <= columns
    assert mapper.get_property("ticket")
    assert mapper.get_property("created_by")


def test_enums_expose_required_values() -> None:
    from app.models.enums import TicketPriority, TicketStatus, UserRole

    assert {e.value for e in UserRole} == {"ADMIN", "AGENT", "USER"}
    assert {e.value for e in TicketPriority} == {"LOW", "MEDIUM", "HIGH", "URGENT"}
    assert {e.value for e in TicketStatus} == {
        "OPEN",
        "IN_PROGRESS",
        "RESOLVED",
        "CLOSED",
        "CANCELLED",
    }


def test_session_exports_async_factory() -> None:
    from app.db.session import async_session_maker, engine, get_db

    assert engine is not None
    assert async_session_maker is not None
    assert callable(get_db)


def test_seed_constants_define_fixed_users() -> None:
    from app.db.seed import SEED_USERS

    assert 3 <= len(SEED_USERS) <= 5
    emails = [u["email"] for u in SEED_USERS]
    assert len(emails) == len(set(emails))
    assert any(u["role"].value == "ADMIN" if hasattr(u["role"], "value") else u["role"] == "ADMIN" for u in SEED_USERS)
    for user in SEED_USERS:
        assert isinstance(user["id"], uuid.UUID)
        assert user["name"]
        assert "@" in user["email"]
        assert user["password"]
        assert "hashed_password" not in user
