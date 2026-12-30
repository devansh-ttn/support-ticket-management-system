import argparse
import asyncio
import sys

import structlog

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import build_engine, build_session_factory
from app.services.seed import SeedConfigError, parse_seed_users, seed_users

logger = structlog.get_logger()


async def run_seed() -> int:
    settings = get_settings()
    password = settings.seed_user_password
    if password is None or not password.get_secret_value():
        logger.error("seed_failed", reason="SEED_USER_PASSWORD is not set")
        return 1
    try:
        specs = parse_seed_users(settings.seed_users)
    except SeedConfigError as exc:
        logger.error("seed_failed", reason=str(exc))
        return 1

    engine = build_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
    )
    try:
        async with build_session_factory(engine)() as session:
            created = await seed_users(session, specs, password.get_secret_value())
            await session.commit()
    finally:
        await engine.dispose()
    logger.info("seed_done", created=created, skipped=len(specs) - len(created))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    parser.add_argument("command", choices=["seed"])
    parser.parse_args(argv)
    configure_logging(get_settings())
    return asyncio.run(run_seed())


if __name__ == "__main__":
    sys.exit(main())
