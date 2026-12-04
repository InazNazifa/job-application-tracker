"""AC1-AC3, AC5, AC6: the application register, its input checks, history and date rules."""

from datetime import date, datetime

import pytest

from jobs import applications as apps
from jobs.errors import InputError

TODAY = date(2026, 12, 5)
Form = apps.ApplicationForm


def full_form(**changes) -> apps.ApplicationForm:
    values = {
        "company": "Kelana Analytics Sdn Bhd", "role": "Data Analyst", "source": "LinkedIn",
        "location": "Petaling Jaya", "link": "https://example.com/jobs/123",
        "job_text": "We need SQL and Power BI.\nTwo years of Python.",
        "applied_date": "2026-12-01", "follow_up_date": "2026-12-10", "notes": "Met at a fair",
    }
    values.update(changes)
    return Form(**values)


def application_count(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]


# ---------- AC1: add ----------

def test_full_record_reads_back_unchanged(conn):
    app_id = apps.add_application(conn, full_form(), "Applied", TODAY)
    saved = apps.get_application(conn, app_id)
    assert saved == {
        "id": app_id, "company": "Kelana Analytics Sdn Bhd", "role": "Data Analyst",
        "location": "Petaling Jaya", "source": "LinkedIn", "link": "https://example.com/jobs/123",
        "job_text": "We need SQL and Power BI.\nTwo years of Python.",
        "applied_date": "2026-12-01", "status": "Applied", "follow_up_date": "2026-12-10",
        "notes": "Met at a fair",
    }


def test_quick_path_needs_only_company_role_source_and_status(conn):
    app_id = apps.add_application(
        conn, Form(company="Acme", role="Analyst", source="Referral"), "Saved", TODAY)
    saved = apps.get_application(conn, app_id)
    assert (saved["company"], saved["role"], saved["source"], saved["status"]) == (
        "Acme", "Analyst", "Referral", "Saved")
    assert saved["applied_date"] is None and saved["follow_up_date"] is None
    assert saved["link"] == "" and saved["notes"] == ""


@pytest.mark.parametrize(("company", "role", "message"), [
    ("", "Analyst", "Company is required."),
    ("   ", "Analyst", "Company is required."),
    ("Acme", "", "Role is required."),
    (None, "Analyst", "Company is required."),
])
def test_missing_company_or_role_is_refused_and_nothing_saved(conn, company, role, message):
    with pytest.raises(InputError, match=message):
        apps.add_application(conn, Form(company=company, role=role), "Saved", TODAY)
    assert application_count(conn) == 0


def test_unknown_starting_status_is_refused(conn):
    with pytest.raises(InputError, match="Unknown status"):
        apps.add_application(conn, Form(company="A", role="B"), "Hired", TODAY)
    assert application_count(conn) == 0


# ---------- AC2: input checks ----------

@pytest.mark.parametrize(("changes", "message"), [
    ({"link": "www.example.com"}, "Link must start with http:// or https://"),
    ({"link": "javascript:alert(1)"}, "Link must start with http:// or https://"),
    ({"job_text": "x" * 20_001}, "Job description is too long"),
    ({"applied_date": "2026-02-30"}, "Applied date must be a real date"),
    ({"applied_date": "next week"}, "Applied date must be a real date"),
    ({"applied_date": 20261201}, "Applied date must be a real date"),
    ({"applied_date": "2026-12-07"}, "more than 1 day in the future"),
    ({"source": "Facebook"}, "Unknown source 'Facebook'"),
    ({"company": 123}, "Company must be text"),
    ({"role": "r" * 201}, "Role is too long"),
    ({"follow_up_date": "2026-11-30"}, "on or after the applied date"),
])
def test_bad_input_gives_a_plain_message_and_saves_nothing(conn, changes, message):
    with pytest.raises(InputError, match=message):
        apps.add_application(conn, full_form(**changes), "Applied", TODAY)
    assert application_count(conn) == 0


def test_limits_are_inclusive(conn):
    app_id = apps.add_application(
        conn, full_form(job_text="x" * 20_000, applied_date="2026-12-06"), "Applied", TODAY)
    assert len(apps.get_application(conn, app_id)["job_text"]) == 20_000


@pytest.mark.parametrize("typed", ["2026-12-01", "01/12/2026", date(2026, 12, 1),
                                   datetime(2026, 12, 1, 9, 30)])
def test_dates_accept_iso_day_first_and_date_objects(conn, typed):
    app_id = apps.add_application(conn, full_form(applied_date=typed), "Applied", TODAY)
    assert apps.get_application(conn, app_id)["applied_date"] == "2026-12-01"


@pytest.mark.parametrize("text", ["<script>alert(1)</script>",
                                  "x'); DROP TABLE applications;--"])
def test_risky_text_is_stored_exactly_as_typed(conn, text):
    app_id = apps.add_application(
        conn, full_form(company=text, role=text, notes=text), "Saved", TODAY)
    saved = apps.get_application(conn, app_id)
    assert saved["company"] == saved["role"] == saved["notes"] == text
    assert apps.list_applications(conn, search=text)[0]["id"] == app_id
    assert application_count(conn) == 1  # the table is still there


# ---------- AC3: list, filter, search, edit ----------

@pytest.fixture
def three(conn):
    apps.add_application(conn, Form(company="Acme Bhd", role="Data Analyst",
                                    source="LinkedIn"), "Saved", TODAY)
    apps.add_application(conn, Form(company="Borneo Labs", role="BI Developer",
                                    source="Referral", applied_date="2026-12-01"),
                         "Applied", TODAY)
    apps.add_application(conn, Form(company="Cendana Foods", role="Finance Analyst",
                                    source="LinkedIn", applied_date="2026-11-20"),
                         "Applied", TODAY)
    return conn


def companies(rows):
    return [row["company"] for row in rows]


def test_list_shows_every_application_newest_first_with_table_columns(three):
    rows = apps.list_applications(three)
    assert companies(rows) == ["Cendana Foods", "Borneo Labs", "Acme Bhd"]
    assert set(rows[0]) == {"id", "company", "role", "location", "source", "status",
                            "applied_date", "follow_up_date"}


def test_filter_by_status_and_source(three):
    assert companies(apps.list_applications(three, status="Applied")) == [
        "Cendana Foods", "Borneo Labs"]
    assert companies(apps.list_applications(three, source="LinkedIn")) == [
        "Cendana Foods", "Acme Bhd"]
    assert companies(apps.list_applications(three, status="Applied", source="LinkedIn")) == [
        "Cendana Foods"]


def test_search_is_case_insensitive_on_company_or_role(three):
    assert companies(apps.list_applications(three, search="ANALYST")) == [
        "Cendana Foods", "Acme Bhd"]
    assert companies(apps.list_applications(three, search="borneo")) == ["Borneo Labs"]
    assert companies(apps.list_applications(three, search="  ")) == companies(
        apps.list_applications(three))


def test_search_treats_wildcards_as_plain_text(three):
    assert apps.list_applications(three, search="%") == []
    assert apps.list_applications(three, search="_") == []


def test_empty_database_and_no_match_messages(conn):
    # Local mode has no load-sample control, so its message must not promise one (dry run).
    assert apps.list_message(conn, apps.list_applications(conn), is_demo=False) == (
        "No applications yet. Add one above or import a CSV on Settings.")
    assert "reload the page" in apps.list_message(conn, [], is_demo=True)
    apps.add_application(conn, Form(company="Acme", role="Analyst"), "Saved", TODAY)
    for is_demo in (False, True):
        assert apps.list_message(conn, apps.list_applications(conn, search="zzz"),
                                 is_demo) == "No applications match"
        assert apps.list_message(conn, apps.list_applications(conn), is_demo) is None


def test_edit_changes_fields_but_not_status_or_history(conn):
    app_id = apps.add_application(conn, full_form(), "Applied", TODAY)
    form = apps.form_from_application(apps.get_application(conn, app_id))
    form.notes = "Called the recruiter"
    form.follow_up_date = "2026-12-20"
    form.location = "Kuala Lumpur"
    apps.edit_application(conn, app_id, form, TODAY)
    saved = apps.get_application(conn, app_id)
    assert (saved["notes"], saved["follow_up_date"], saved["location"]) == (
        "Called the recruiter", "2026-12-20", "Kuala Lumpur")
    assert saved["status"] == "Applied"
    assert len(apps.history(conn, app_id)) == 1


def test_edit_with_bad_input_changes_nothing(conn):
    app_id = apps.add_application(conn, full_form(), "Applied", TODAY)
    before = apps.get_application(conn, app_id)
    form = apps.form_from_application(before)
    form.company = ""
    with pytest.raises(InputError, match="Company is required"):
        apps.edit_application(conn, app_id, form, TODAY)
    assert apps.get_application(conn, app_id) == before


def test_editing_a_missing_application_gives_a_message(conn):
    with pytest.raises(InputError, match="Application 99 was not found"):
        apps.edit_application(conn, 99, full_form(), TODAY)


# ---------- AC5: status history ----------

def test_history_has_a_row_per_change_newest_first(conn):
    app_id = apps.add_application(
        conn, Form(company="Acme", role="Analyst"), "Saved", date(2026, 11, 30))
    days = [date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 3), date(2026, 12, 3)]
    for status, day in zip(["Applied", "Screening", "Interview", "Offer"], days):
        apps.change_status(conn, app_id, status, day)
    with pytest.raises(InputError):
        apps.change_status(conn, app_id, "Rejected", TODAY)  # refused: adds no row

    rows = apps.history(conn, app_id)
    assert [(r["from_status"], r["to_status"], r["changed_at"]) for r in rows] == [
        ("Interview", "Offer", "2026-12-03"),
        ("Screening", "Interview", "2026-12-03"),
        ("Applied", "Screening", "2026-12-02"),
        ("Saved", "Applied", "2026-12-01"),
        (None, "Saved", "2026-11-30"),
    ]


def test_first_history_row_is_from_nothing_to_the_starting_status(conn):
    app_id = apps.add_application(conn, full_form(), "Interview", TODAY)
    assert apps.history(conn, app_id) == [
        {"id": 1, "from_status": None, "to_status": "Interview", "changed_at": "2026-12-05"}]


# ---------- AC6: date rules ----------

def test_moving_to_applied_sets_blank_applied_date_to_today_and_follow_up_plus_7(conn):
    app_id = apps.add_application(conn, Form(company="Acme", role="Analyst"), "Saved", TODAY)
    apps.change_status(conn, app_id, "Applied", TODAY)
    saved = apps.get_application(conn, app_id)
    assert (saved["applied_date"], saved["follow_up_date"]) == ("2026-12-05", "2026-12-12")


def test_moving_to_applied_keeps_an_existing_applied_date(conn):
    app_id = apps.add_application(
        conn, Form(company="Acme", role="Analyst", applied_date="2026-12-02"), "Saved", TODAY)
    apps.change_status(conn, app_id, "Applied", TODAY)
    saved = apps.get_application(conn, app_id)
    assert (saved["applied_date"], saved["follow_up_date"]) == ("2026-12-02", "2026-12-09")


def test_adding_as_applied_follows_the_same_rule(conn):
    app_id = apps.add_application(conn, Form(company="Acme", role="Analyst"), "Applied", TODAY)
    saved = apps.get_application(conn, app_id)
    assert (saved["applied_date"], saved["follow_up_date"]) == ("2026-12-05", "2026-12-12")


def test_adding_as_applied_refuses_a_typed_follow_up_before_today(conn):
    form = Form(company="Acme", role="Analyst", follow_up_date="2026-12-01")
    with pytest.raises(InputError, match="on or after the applied date"):
        apps.add_application(conn, form, "Applied", TODAY)


@pytest.mark.parametrize("closing", ["Offer", "Rejected", "Withdrawn"])
def test_closing_statuses_clear_the_follow_up_date(conn, closing):
    app_id = apps.add_application(conn, full_form(), "Applied", TODAY)
    apps.change_status(conn, app_id, closing, TODAY)
    assert apps.get_application(conn, app_id)["follow_up_date"] is None


def test_follow_up_can_be_edited_to_the_applied_date_but_not_before(conn):
    app_id = apps.add_application(conn, full_form(), "Applied", TODAY)
    form = apps.form_from_application(apps.get_application(conn, app_id))
    form.follow_up_date = "2026-12-01"  # same day as applied: allowed
    apps.edit_application(conn, app_id, form, TODAY)
    form.follow_up_date = "2026-11-30"
    with pytest.raises(InputError, match="on or after the applied date"):
        apps.edit_application(conn, app_id, form, TODAY)
    assert apps.get_application(conn, app_id)["follow_up_date"] == "2026-12-01"
