import uuid
from collections.abc import Callable

import pytest

from app.core.actor import Actor
from app.core.errors import ForbiddenError
from app.models.user import Role
from app.services.permissions import ensure_admin, ensure_roles, ensure_staff


def _actor(role: Role) -> Actor:
    return Actor(id=uuid.uuid4(), role=role)


@pytest.mark.parametrize(
    ("helper", "allowed"),
    [
        (ensure_admin, {Role.ADMIN}),
        (ensure_staff, {Role.AGENT, Role.ADMIN}),
    ],
)
@pytest.mark.parametrize("role", list(Role))
def test_helpers_allow_exactly_the_listed_roles(
    helper: Callable[[Actor], None], allowed: set[Role], role: Role
) -> None:
    if role in allowed:
        helper(_actor(role))
    else:
        with pytest.raises(ForbiddenError):
            helper(_actor(role))


def test_ensure_roles_with_no_roles_denies_everyone() -> None:
    with pytest.raises(ForbiddenError):
        ensure_roles(_actor(Role.ADMIN))
