from collections.abc import Collection, Sequence

from sqlalchemy import func, select

from app.models.user import Role, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        return await self.session.scalar(stmt)

    async def list_active_by_roles(self, roles: Collection[Role]) -> Sequence[User]:
        stmt = (
            select(User)
            .where(User.role.in_(roles), User.is_active.is_(True))
            .order_by(func.lower(User.full_name), User.id)
        )
        return (await self.session.scalars(stmt)).all()
