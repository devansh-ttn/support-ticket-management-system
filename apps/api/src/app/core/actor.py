import uuid
from dataclasses import dataclass

from app.models.user import Role


@dataclass(frozen=True)
class Actor:
    """The authenticated caller. Services take this, never a request object."""

    id: uuid.UUID
    role: Role
