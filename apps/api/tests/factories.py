import itertools

from app.core.security import hash_password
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
