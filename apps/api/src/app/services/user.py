from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import Role, User
from app.repositories.user import UserRepository


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.users = UserRepository(session)

    async def team(self) -> Sequence[User]:
        """Active agents and admins, for the assignment picker. Open to every signed-in user."""
        return await self.users.list_active_by_roles((Role.AGENT, Role.ADMIN))
