"""AC4: allowed status moves come from status.py; every other move is refused."""

from datetime import date

import pytest

from jobs import applications as apps
from jobs.errors import InputError
from jobs.status import ALLOWED_MOVES, STATUSES, check_move

TODAY = date(2026, 12, 5)
ALLOWED = [(old, new) for old, targets in ALLOWED_MOVES.items() for new in targets]
REFUSED = [(old, new) for old in STATUSES for new in STATUSES if (old, new) not in ALLOWED]


def add(conn, status):
    form = apps.ApplicationForm(company="Acme", role="Analyst", applied_date="2026-12-01")
    return apps.add_application(conn, form, status, TODAY)


def test_statuses_are_exactly_the_eight_from_the_requirements():
    assert STATUSES == ("Saved", "Applied", "Screening", "Interview", "Offer", "Rejected",
                        "Withdrawn", "No reply")
    assert set(ALLOWED_MOVES) == set(STATUSES)


def test_moves_match_assumption_6():
    assert ALLOWED_MOVES["Saved"] == ("Applied", "Withdrawn")
    assert ALLOWED_MOVES["No reply"] == ("Screening", "Interview", "Rejected", "Withdrawn")
    assert ALLOWED_MOVES["Offer"] == ("Withdrawn",)
    assert ALLOWED_MOVES["Rejected"] == () and ALLOWED_MOVES["Withdrawn"] == ()
    assert len(ALLOWED) == 22


@pytest.mark.parametrize(("old", "new"), ALLOWED)
def test_every_allowed_move_succeeds(conn, old, new):
    app_id = add(conn, old)
    apps.change_status(conn, app_id, new, TODAY)
    assert apps.get_application(conn, app_id)["status"] == new
    assert apps.history(conn, app_id)[0]["to_status"] == new


@pytest.mark.parametrize(("old", "new"), REFUSED)
def test_every_other_move_is_refused_and_changes_nothing(conn, old, new):
    app_id = add(conn, old)
    before = apps.get_application(conn, app_id)
    with pytest.raises(InputError, match=f"Cannot move from {old} to {new}"):
        apps.change_status(conn, app_id, new, TODAY)
    assert apps.get_application(conn, app_id) == before
    assert len(apps.history(conn, app_id)) == 1


@pytest.mark.parametrize(("old", "new", "expected"), [
    ("Saved", "Offer", "Allowed next statuses: Applied, Withdrawn."),
    ("Rejected", "Interview", "Rejected is final"),
    ("Interview", "Applied", "Allowed next statuses: Offer, Rejected, Withdrawn, No reply."),
    ("Offer", "Rejected", "Allowed next statuses: Withdrawn."),
])
def test_refusal_lists_the_allowed_next_statuses(old, new, expected):
    with pytest.raises(InputError) as error:
        check_move(old, new)
    assert expected in str(error.value)


def test_unknown_status_is_refused():
    with pytest.raises(InputError, match="Unknown status 'Hired'"):
        check_move("Applied", "Hired")
