import uuid
from datetime import datetime

from sqlalchemy import select, update

from app.models.session import UserSession
from app.repositories.base import BaseRepository


class SessionRepository(BaseRepository[UserSession]):
    model = UserSession

    async def get_by_token_hash(
        self, token_hash: str, *, for_update: bool = False
    ) -> UserSession | None:
        stmt = select(UserSession).where(UserSession.refresh_token_hash == token_hash)
        if for_update:
            # Serialises concurrent refreshes of one token: the loser sees it as rotated.
            stmt = stmt.with_for_update()
        return await self.session.scalar(stmt)

    async def revoke_family(self, family_id: uuid.UUID, at: datetime) -> None:
        stmt = (
            update(UserSession)
            .where(UserSession.family_id == family_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=at)
        )
        await self.session.execute(stmt)
