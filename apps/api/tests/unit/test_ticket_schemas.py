import pytest
from pydantic import ValidationError

from app.models.ticket import TicketPriority
from app.schemas.ticket import AssigneeUpdate, TicketCreate, TicketUpdate

GOOD_TITLE = "Printer is jammed"
GOOD_DESCRIPTION = "The printer on floor two jams on every job."


def _create(**overrides: object) -> TicketCreate:
    return TicketCreate.model_validate(
        {"title": GOOD_TITLE, "description": GOOD_DESCRIPTION, **overrides}
    )


@pytest.mark.parametrize(("length", "valid"), [(2, False), (3, True), (200, True), (201, False)])
def test_title_length_boundaries(length: int, valid: bool) -> None:
    if valid:
        assert len(_create(title="t" * length).title) == length
    else:
        with pytest.raises(ValidationError):
            _create(title="t" * length)


@pytest.mark.parametrize(("length", "valid"), [(9, False), (10, True), (5000, True), (5001, False)])
def test_description_length_boundaries(length: int, valid: bool) -> None:
    if valid:
        assert len(_create(description="d" * length).description) == length
    else:
        with pytest.raises(ValidationError):
            _create(description="d" * length)


def test_strings_are_trimmed_and_whitespace_only_is_rejected() -> None:
    assert _create(title=f"  {GOOD_TITLE}  ").title == GOOD_TITLE
    with pytest.raises(ValidationError):
        _create(title="     ")
    with pytest.raises(ValidationError):
        _create(description=" " * 20)


def test_priority_defaults_to_medium_and_rejects_unknown_values() -> None:
    assert _create().priority is TicketPriority.MEDIUM
    with pytest.raises(ValidationError):
        _create(priority="critical")


@pytest.mark.parametrize("field", ["creatorId", "creator_id", "status", "assignedToId"])
def test_create_rejects_server_controlled_fields(field: str) -> None:
    with pytest.raises(ValidationError):
        _create(**{field: "anything"})


def test_create_accepts_camel_case_and_python_names() -> None:
    assert (
        TicketCreate.model_validate(
            {"title": GOOD_TITLE, "description": GOOD_DESCRIPTION, "priority": "urgent"}
        ).priority
        is TicketPriority.URGENT
    )


def test_update_is_partial_and_only_reports_sent_fields() -> None:
    update = TicketUpdate.model_validate({"priority": "high"})
    assert update.changes() == {"priority": TicketPriority.HIGH}


def test_update_rejects_empty_body_and_nulls() -> None:
    with pytest.raises(ValidationError):
        TicketUpdate.model_validate({})
    with pytest.raises(ValidationError):
        TicketUpdate.model_validate({"title": None})


@pytest.mark.parametrize("field", ["status", "assignedToId", "creatorId"])
def test_update_cannot_touch_status_assignment_or_creator(field: str) -> None:
    with pytest.raises(ValidationError):
        TicketUpdate.model_validate({"title": GOOD_TITLE, field: "x"})


def test_assignee_update_requires_the_key_but_allows_null() -> None:
    assert AssigneeUpdate.model_validate({"assignedToId": None}).assigned_to_id is None
    with pytest.raises(ValidationError):
        AssigneeUpdate.model_validate({})
