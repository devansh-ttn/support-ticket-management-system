from alembic import command

from tests.db_utils import alembic_config, fetch_all

_TABLES = "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"


def _app_tables(url: str) -> set[str]:
    return {str(r[0]) for r in fetch_all(url, _TABLES)} - {"alembic_version"}


def test_upgrade_downgrade_upgrade(scratch_database: str) -> None:
    config = alembic_config(scratch_database)

    command.upgrade(config, "head")
    assert _app_tables(scratch_database) == {"users", "sessions", "tickets"}

    command.downgrade(config, "base")
    assert _app_tables(scratch_database) == set()

    command.upgrade(config, "head")
    assert _app_tables(scratch_database) == {"users", "sessions", "tickets"}


def test_models_match_migrations(scratch_database: str) -> None:
    config = alembic_config(scratch_database)
    command.upgrade(config, "head")
    command.check(config)  # raises if autogenerate would produce any change
