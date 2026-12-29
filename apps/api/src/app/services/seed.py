from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import Role, User
from app.repositories.user import UserRepository


class SeedConfigError(ValueError):
    pass


@dataclass(frozen=True)
class SeedUser:
    email: str
    role: Role
    full_name: str


def parse_seed_users(raw: str) -> list[SeedUser]:
    """Parse "email:role:Full Name,email:role:Full Name" into seed specs."""
    users: list[SeedUser] = []
    for entry in filter(None, (part.strip() for part in raw.split(","))):
        email, sep, rest = entry.partition(":")
        role_text, sep2, full_name = rest.partition(":")
        if not (sep and sep2 and email.strip() and full_name.strip()):
            raise SeedConfigError(f"Invalid SEED_USERS entry {entry!r}; use email:role:Full Name")
        try:
            role = Role(role_text.strip())
        except ValueError:
            raise SeedConfigError(f"Invalid role {role_text!r} in SEED_USERS") from None
        users.append(SeedUser(email.strip(), role, full_name.strip()))
    return users


async def seed_users(session: AsyncSession, specs: list[SeedUser], password: str) -> list[str]:
    """Create any missing accounts. Existing accounts are left untouched (idempotent)."""
    repository = UserRepository(session)
    created: list[str] = []
    for spec in specs:
        if await repository.get_by_email(spec.email) is not None:
            continue
        await repository.add(
            User(
                email=spec.email.lower(),
                password_hash=hash_password(password),
                full_name=spec.full_name,
                role=spec.role,
            )
        )
        created.append(spec.email.lower())
    return created
