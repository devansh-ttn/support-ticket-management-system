import uuid

from pydantic import BaseModel

from app.models.user import Role, User


class TeamMemberOut(BaseModel):
    """What any signed-in user may know about an agent or admin (no email)."""

    id: uuid.UUID
    name: str
    role: Role

    @classmethod
    def from_user(cls, user: User) -> "TeamMemberOut":
        return cls(id=user.id, name=user.full_name, role=user.role)
