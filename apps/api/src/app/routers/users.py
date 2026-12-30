from litestar import Controller, get
from litestar.di import NamedDependency
from sqlalchemy.ext.asyncio import AsyncSession

from app.routers.responses import error_responses
from app.schemas.common import Envelope
from app.schemas.user import TeamMemberOut
from app.services.user import UserService


class UserController(Controller):
    path = "/users"
    tags = ["Users"]

    @get(
        "/team",
        summary="Agents and Admins, for the Assignee Picker (Any Signed-In User)",
        responses=error_responses(401),
    )
    async def team(
        self, db_session: NamedDependency[AsyncSession]
    ) -> Envelope[list[TeamMemberOut]]:
        members = await UserService(db_session).team()
        return Envelope(data=[TeamMemberOut.from_user(m) for m in members])
