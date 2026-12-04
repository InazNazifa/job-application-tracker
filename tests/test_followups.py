"""AC7-AC9: due/overdue follow-ups, mark done, postpone and the overdue count."""

from datetime import date

import pytest

from jobs import applications as apps
from jobs import db
from jobs.errors import InputError
from jobs.followups import due_followups, mark_done, postpone

TODAY = date(2026, 12, 5)


def add(conn, company, status, follow_up, applied="2026-11-20"):
    form = apps.ApplicationForm(company=company, role="Analyst", applied_date=applied,
                                follow_up_date=follow_up)
    return apps.add_application(conn, form, status, TODAY)


def ids(items):
    return [item.id for item in items]


@pytest.mark.parametrize(("follow_up", "where", "days_overdue"), [
    ("2026-12-04", "overdue", 1),     # follow-up was yesterday
    ("2026-12-05", "due_today", 0),   # follow-up is today
    ("2026-12-06", None, None),       # follow-up is tomorrow: not listed yet
])
def test_day_before_same_day_and_day_after(conn, follow_up, where, days_overdue):
    app_id = add(conn, "Acme", "Applied", follow_up)
    result = due_followups(conn, TODAY)
    if where is None:
        assert result.overdue == [] and result.due_today == []
        return
    [item] = getattr(result, where)
    assert (item.id, item.days_overdue, item.follow_up_date) == (app_id, days_overdue, follow_up)


@pytest.mark.parametrize("status", ["Applied", "Screening", "Interview"])
def test_followed_up_statuses_are_listed(conn, status):
    add(conn, "Acme", status, "2026-12-01")
    assert due_followups(conn, TODAY).overdue_count == 1


@pytest.mark.parametrize("status", ["Saved", "Offer", "Rejected", "Withdrawn", "No reply"])
def test_other_statuses_are_never_listed(conn, status):
    add(conn, "Acme", status, "2026-12-01")
    # add_application clears the date for closed statuses; set it directly to be sure the
    # status alone keeps them off the list.
    conn.execute("UPDATE applications SET follow_up_date = '2026-12-01'")
    result = due_followups(conn, TODAY)
    assert result.overdue == [] and result.due_today == []


def test_split_and_oldest_first(conn):
    newer = add(conn, "Newer", "Applied", "2026-12-03")
    oldest = add(conn, "Oldest", "Interview", "2026-11-25")
    today_a = add(conn, "Today A", "Screening", "2026-12-05")
    today_b = add(conn, "Today B", "Applied", "2026-12-05")
    add(conn, "Later", "Applied", "2026-12-20")
    add(conn, "No date", "Applied", None, applied=None)
    conn.execute("UPDATE applications SET follow_up_date = NULL WHERE company = 'No date'")

    result = due_followups(conn, TODAY)
    assert ids(result.overdue) == [oldest, newer]
    assert [item.days_overdue for item in result.overdue] == [10, 2]
    assert ids(result.due_today) == [today_a, today_b]
    assert result.overdue_count == 2


def test_sidebar_label_shows_zero_overdue(conn):
    assert due_followups(conn, TODAY).sidebar_label == "0 overdue"
    add(conn, "Acme", "Applied", "2026-12-01")
    add(conn, "Beta", "Applied", "2026-12-05")  # due today is not overdue
    assert due_followups(conn, TODAY).sidebar_label == "1 overdue"


def test_mark_done_removes_it_and_adds_a_note_that_survives_reload(tmp_path):
    path = tmp_path / "jobs.db"
    conn = db.connect(path)
    app_id = add(conn, "Acme", "Applied", "2026-12-01")
    mark_done(conn, app_id, TODAY)
    conn.close()

    conn = db.connect(path)
    saved = apps.get_application(conn, app_id)
    assert saved["follow_up_date"] is None
    assert saved["notes"] == "Followed up on 2026-12-05"
    assert due_followups(conn, TODAY).overdue == []
    conn.close()


def test_mark_done_adds_the_note_on_a_new_line(conn):
    form = apps.ApplicationForm(company="Acme", role="Analyst", applied_date="2026-11-20",
                                follow_up_date="2026-12-01", notes="Recruiter: Aina")
    app_id = apps.add_application(conn, form, "Applied", TODAY)
    mark_done(conn, app_id, TODAY)
    assert apps.get_application(conn, app_id)["notes"] == (
        "Recruiter: Aina\nFollowed up on 2026-12-05")


@pytest.mark.parametrize(("days", "expected"), [(1, "2026-12-06"), (30, "2027-01-04"),
                                                ("7", "2026-12-12"), (" 3 ", "2026-12-08")])
def test_postpone_moves_the_date_from_today_and_survives_reload(tmp_path, days, expected):
    path = tmp_path / "jobs.db"
    conn = db.connect(path)
    app_id = add(conn, "Acme", "Applied", "2026-12-01")
    assert postpone(conn, app_id, days, TODAY) == expected
    conn.close()

    conn = db.connect(path)
    assert apps.get_application(conn, app_id)["follow_up_date"] == expected
    assert due_followups(conn, TODAY).overdue == []
    conn.close()


@pytest.mark.parametrize("days", [0, -1, 31, "abc", "", None, 2.5, True])
def test_bad_postpone_is_refused_and_changes_nothing(conn, days):
    app_id = add(conn, "Acme", "Applied", "2026-12-01")
    with pytest.raises(InputError, match="whole number of days from 1 to 30"):
        postpone(conn, app_id, days, TODAY)
    assert apps.get_application(conn, app_id)["follow_up_date"] == "2026-12-01"


def test_missing_application_gives_a_message(conn):
    with pytest.raises(InputError, match="was not found"):
        mark_done(conn, 42, TODAY)
    with pytest.raises(InputError, match="was not found"):
        postpone(conn, 42, 3, TODAY)
