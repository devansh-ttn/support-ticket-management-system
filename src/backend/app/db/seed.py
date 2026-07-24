"""Deterministic seed payload and async seeder for local development.

Run with UV (from ``src/backend``)::

    uv run -m app.db.seed

Default credentials (local/dev only)::

    admin@example.com / AdminPass123!  (ADMIN)
    agent@example.com / AgentPass123!  (AGENT)
    user@example.com  / UserPass123!   (USER)
"""

from __future__ import annotations

import argparse
import asyncio
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.db.session import async_session_maker, engine
from app.models import Comment, Ticket, TicketPriority, TicketStatus, User, UserRole

# Fixed UUIDs keep SQL dumps and API demos stable across environments.
SEED_USERS: list[dict[str, Any]] = [
    {
        "id": uuid.UUID("11111111-1111-1111-1111-111111111111"),
        "name": "Alice Admin",
        "email": "admin@example.com",
        "role": UserRole.ADMIN,
        "password": "AdminPass123!",
    },
    {
        "id": uuid.UUID("22222222-2222-2222-2222-222222222222"),
        "name": "Bob Support",
        "email": "agent@example.com",
        "role": UserRole.AGENT,
        "password": "AgentPass123!",
    },
    {
        "id": uuid.UUID("33333333-3333-3333-3333-333333333333"),
        "name": "Charlie User",
        "email": "user@example.com",
        "role": UserRole.USER,
        "password": "UserPass123!",
    },
    {
        "id": uuid.UUID("44444444-4444-4444-4444-444444444444"),
        "name": "Dana Agent",
        "email": "dana.agent@example.com",
        "role": UserRole.AGENT,
        "password": "AgentPass123!",
    },
]


def _user_orm_payload(raw: dict[str, Any]) -> dict[str, Any]:
    """Map seed dict to User columns (hash password, drop plaintext)."""
    return {
        "id": raw["id"],
        "name": raw["name"],
        "email": str(raw["email"]).lower(),
        "role": raw["role"],
        "hashed_password": get_password_hash(raw["password"]),
        "is_active": True,
    }


SEED_TICKETS: list[dict[str, Any]] = [
    {
        "id": uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        "title": "Cannot reset password",
        "description": "SSO users receive HTTP 500 when requesting a password reset link.",
        "priority": TicketPriority.HIGH,
        "status": TicketStatus.OPEN,
        "created_by_id": SEED_USERS[2]["id"],
        "assigned_to_id": SEED_USERS[1]["id"],
    },
    {
        "id": uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"),
        "title": "Dashboard widgets blank on Safari",
        "description": "Ticket metrics widgets render empty on Safari 17; Chrome is fine.",
        "priority": TicketPriority.MEDIUM,
        "status": TicketStatus.IN_PROGRESS,
        "created_by_id": SEED_USERS[2]["id"],
        "assigned_to_id": SEED_USERS[3]["id"],
    },
    {
        "id": uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc"),
        "title": "Export CSV truncates long descriptions",
        "description": "CSV export cuts descriptions longer than 255 characters.",
        "priority": TicketPriority.URGENT,
        "status": TicketStatus.RESOLVED,
        "created_by_id": SEED_USERS[0]["id"],
        "assigned_to_id": SEED_USERS[1]["id"],
    },
]

SEED_COMMENTS: list[dict[str, Any]] = [
    {
        "id": uuid.UUID("dddddddd-dddd-dddd-dddd-dddddddddddd"),
        "ticket_id": SEED_TICKETS[0]["id"],
        "message": "Reproduced on staging with an SSO test account.",
        "created_by_id": SEED_USERS[1]["id"],
    },
    {
        "id": uuid.UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"),
        "ticket_id": SEED_TICKETS[1]["id"],
        "message": "Investigating WebKit CSS grid issue; patch in progress.",
        "created_by_id": SEED_USERS[3]["id"],
    },
    {
        "id": uuid.UUID("ffffffff-ffff-ffff-ffff-ffffffffffff"),
        "ticket_id": SEED_TICKETS[2]["id"],
        "message": "Increased CSV field quoting and verified long descriptions.",
        "created_by_id": SEED_USERS[1]["id"],
    },
]


async def _upsert_users(session: AsyncSession) -> None:
    for raw in SEED_USERS:
        payload = _user_orm_payload(raw)
        existing = await session.get(User, payload["id"])
        if existing is None:
            session.add(User(**payload))
            continue
        existing.name = payload["name"]
        existing.email = payload["email"]
        existing.role = payload["role"]
        existing.hashed_password = payload["hashed_password"]
        existing.is_active = payload["is_active"]


async def _upsert_tickets(session: AsyncSession) -> None:
    for payload in SEED_TICKETS:
        existing = await session.get(Ticket, payload["id"])
        if existing is None:
            session.add(Ticket(**payload))
            continue
        for key, value in payload.items():
            if key != "id":
                setattr(existing, key, value)


async def _upsert_comments(session: AsyncSession) -> None:
    for payload in SEED_COMMENTS:
        existing = await session.get(Comment, payload["id"])
        if existing is None:
            session.add(Comment(**payload))
            continue
        existing.message = payload["message"]
        existing.ticket_id = payload["ticket_id"]
        existing.created_by_id = payload["created_by_id"]


async def seed_database() -> None:
    """Insert or update canonical seed rows (idempotent by fixed UUID)."""
    async with async_session_maker() as session:
        await _upsert_users(session)
        await session.flush()
        await _upsert_tickets(session)
        await session.flush()
        await _upsert_comments(session)
        await session.commit()

    async with async_session_maker() as session:
        user_count = len((await session.execute(select(User))).scalars().all())
        ticket_count = len((await session.execute(select(Ticket))).scalars().all())
        comment_count = len((await session.execute(select(Comment))).scalars().all())
        print(
            f"Seed complete: users={user_count}, tickets={ticket_count}, "
            f"comments={comment_count}"
        )


async def _main() -> None:
    try:
        await seed_database()
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed ticket database")
    parser.parse_args()
    asyncio.run(_main())


if __name__ == "__main__":
    main()
