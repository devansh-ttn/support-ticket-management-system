from litestar import Controller, get
from litestar.di import NamedDependency
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.common import Envelope
from app.schemas.user import TeamMemberOut
from app.services.user import UserService


class UserController(Controller):
    path = "/users"

    @get("/team", summary="Agents and admins, for the assignee picker (any signed-in user)")
    async def team(
        self, db_session: NamedDependency[AsyncSession]
    ) -> Envelope[list[TeamMemberOut]]:
        members = await UserService(db_session).team()
        return Envelope(data=[TeamMemberOut.from_user(m) for m in members])
