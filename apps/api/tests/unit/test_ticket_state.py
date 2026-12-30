"""The state machine table, checked against a hand-written matrix that does not import it."""

import pytest

from app.domain.ticket_state import TRANSITIONS, allowed_next, can_transition
from app.models.ticket import TicketStatus

ALL = [s.value for s in TicketStatus]

# Hand-written on purpose: an accidental edit of TRANSITIONS must fail here (FR-16).
EXPECTED: dict[str, set[str]] = {
    "open": {"in_progress", "cancelled"},
    "in_progress": {"resolved", "cancelled"},
    "resolved": {"closed", "cancelled"},
    "closed": set(),
    "cancelled": set(),
}


def test_expected_matrix_covers_every_status() -> None:
    assert set(EXPECTED) == set(ALL)


@pytest.mark.parametrize("current", ALL)
@pytest.mark.parametrize("target", ALL)
def test_can_transition_matches_hand_written_matrix(current: str, target: str) -> None:
    assert can_transition(TicketStatus(current), TicketStatus(target)) is (
        target in EXPECTED[current]
    )


@pytest.mark.parametrize("current", ALL)
def test_allowed_next_matches_hand_written_matrix(current: str) -> None:
    assert {s.value for s in allowed_next(TicketStatus(current))} == EXPECTED[current]


def test_same_status_is_never_a_transition() -> None:
    assert not any(can_transition(s, s) for s in TicketStatus)


def test_table_has_an_entry_for_every_status() -> None:
    assert set(TRANSITIONS) == set(TicketStatus)
