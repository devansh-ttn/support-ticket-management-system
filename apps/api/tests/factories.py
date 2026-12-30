import itertools
from datetime import timedelta

from app.core.security import create_access_token, hash_password
from app.models.comment import Comment
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import Role, User

_counter = itertools.count(1)

# Dummy values for tests only. The key matches what tests/conftest.py puts in SECRET_KEY.
TEST_SECRET_KEY = "test-secret-key-not-for-production-use-0123456789"  # noqa: S105
TEST_PASSWORD = "Passw0rdOK"  # noqa: S105


def make_user(
    *,
    role: Role = Role.USER,
    email: str | None = None,
    is_active: bool = True,
    password: str | None = None,
) -> User:
    """`password` gets a real argon2 hash (slow); without it the hash is a placeholder."""
    n = next(_counter)
    return User(
        email=email or f"user{n}@example.test",
        password_hash=hash_password(password) if password else "not-a-real-hash",
        full_name=f"Test User {n}",
        role=role,
        is_active=is_active,
    )


def make_ticket(
    *,
    creator: User,
    assignee: User | None = None,
    status: TicketStatus = TicketStatus.OPEN,
    priority: TicketPriority = TicketPriority.MEDIUM,
) -> Ticket:
    n = next(_counter)
    return Ticket(
        title=f"Ticket number {n}",
        description=f"Description for ticket number {n}",
        priority=priority,
        status=status,
        creator_id=creator.id,
        assignee_id=assignee.id if assignee else None,
    )


def make_comment(*, ticket: Ticket, author: User, body: str | None = None) -> Comment:
    n = next(_counter)
    return Comment(ticket_id=ticket.id, author_id=author.id, body=body or f"Comment number {n}")


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(
        user_id=user.id, role=user.role, secret=TEST_SECRET_KEY, ttl=timedelta(minutes=5)
    )
    return {"Authorization": f"Bearer {token}"}
