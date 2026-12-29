import itertools

from app.models.user import Role, User

_counter = itertools.count(1)


def make_user(*, role: Role = Role.USER, email: str | None = None, is_active: bool = True) -> User:
    n = next(_counter)
    return User(
        email=email or f"user{n}@example.test",
        password_hash="not-a-real-hash",  # noqa: S106
        full_name=f"Test User {n}",
        role=role,
        is_active=is_active,
    )
