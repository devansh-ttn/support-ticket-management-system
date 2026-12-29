import pytest

from app.models.user import Role
from app.services.seed import SeedConfigError, SeedUser, parse_seed_users


def test_parses_entries_and_ignores_blanks() -> None:
    parsed = parse_seed_users("a@x.test:admin:Ada Admin, b@x.test:agent:Bob Agent,")
    assert parsed == [
        SeedUser("a@x.test", Role.ADMIN, "Ada Admin"),
        SeedUser("b@x.test", Role.AGENT, "Bob Agent"),
    ]


def test_full_name_may_contain_colons() -> None:
    assert parse_seed_users("a@x.test:user:Ann: the Great")[0].full_name == "Ann: the Great"


@pytest.mark.parametrize("raw", ["nocolons", "a@x.test:admin", "a@x.test:root:Name", ":admin:Name"])
def test_rejects_malformed_entries(raw: str) -> None:
    with pytest.raises(SeedConfigError):
        parse_seed_users(raw)
