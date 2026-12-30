import uuid
from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from app.models.user import Role
from app.repositories.comment import CommentRow
from app.schemas.ticket import CamelModel

# Trimmed before the length check, so whitespace-only input is rejected as too short.
CommentBody = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]


class CommentCreate(CamelModel):
    # No `authorId`: the author comes from the token.
    body: CommentBody


class CommentOut(CamelModel):
    id: uuid.UUID
    ticket_id: uuid.UUID
    author_id: uuid.UUID
    author_name: str
    author_role: Role
    body: str
    created_at: datetime

    @classmethod
    def from_row(cls, row: CommentRow) -> "CommentOut":
        comment = row.comment
        return cls(
            id=comment.id,
            ticket_id=comment.ticket_id,
            author_id=comment.author_id,
            author_name=row.author_name,
            author_role=row.author_role,
            body=comment.body,
            created_at=comment.created_at,
        )
