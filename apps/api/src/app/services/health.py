import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.health import HealthRepository

logger = structlog.get_logger()


class HealthService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = HealthRepository(session)
        self.session = session

    async def is_database_ready(self) -> bool:
        try:
            await self.repository.ping()
        except Exception:
            logger.warning("readiness_db_check_failed", exc_info=True)
            await self.session.rollback()
            return False
        return True
