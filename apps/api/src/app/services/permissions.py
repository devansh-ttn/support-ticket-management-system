"""Service-level permission helpers. Authorization lives here, never in the client."""

from app.core.actor import Actor
from app.core.errors import ForbiddenError
from app.models.user import Role


def ensure_roles(actor: Actor, *roles: Role) -> None:
    if actor.role not in roles:
        raise ForbiddenError


def ensure_staff(actor: Actor) -> None:
    ensure_roles(actor, Role.AGENT, Role.ADMIN)


def ensure_admin(actor: Actor) -> None:
    ensure_roles(actor, Role.ADMIN)
