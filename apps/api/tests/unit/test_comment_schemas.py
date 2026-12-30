import pytest
from pydantic import ValidationError

from app.schemas.comment import CommentCreate


def test_body_is_trimmed() -> None:
    assert CommentCreate.model_validate({"body": "  hello  "}).body == "hello"


@pytest.mark.parametrize("body", ["", "   ", "\n\t "])
def test_empty_or_whitespace_body_is_rejected(body: str) -> None:
    with pytest.raises(ValidationError):
        CommentCreate.model_validate({"body": body})


def test_body_length_boundaries() -> None:
    assert CommentCreate.model_validate({"body": "x" * 2000}).body == "x" * 2000
    with pytest.raises(ValidationError):
        CommentCreate.model_validate({"body": "x" * 2001})


@pytest.mark.parametrize("extra", ["authorId", "ticketId", "createdAt"])
def test_unknown_fields_are_rejected(extra: str) -> None:
    with pytest.raises(ValidationError):
        CommentCreate.model_validate({"body": "hi", extra: "x"})
