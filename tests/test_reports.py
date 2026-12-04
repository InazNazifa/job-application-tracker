"""AC19-AC23: dashboard figures. Expected values are counted by hand from the scenario
or recounted with plain SQL, never with the code under test."""

import csv
from datetime import date

import pandas as pd
import pytest

from jobs import applications as apps
from jobs import demo
from jobs.reports import NOT_ENOUGH_DATA, TOO_FEW_NOTE, build_dashboard


def add(conn, source, applied=None, moves=()):
    """Add one application and walk it through `moves`, a list of (status, ISO date).
    With an applied date it starts as Applied on that day, otherwise as Saved."""
    status = "Applied" if applied else "Saved"
    start = date.fromisoformat(applied) if applied else date(2026, 10, 1)
    form = apps.ApplicationForm(company="Example Co", role="Analyst", source=source,
                                applied_date=applied)
    app_id = apps.add_application(conn, form, status, start)
    for to_status, day in moves:
        apps.change_status(conn, app_id, to_status, date.fromisoformat(day))
    return app_id


def add_scenario(conn):
    add(conn, "LinkedIn", "2026-11-02",
        [("Screening", "2026-11-05"), ("Interview", "2026-11-12"), ("Offer", "2026-11-20")])
    add(conn, "LinkedIn", "2026-11-03", [("Rejected", "2026-11-10")])
    add(conn, "LinkedIn", "2026-11-04", [("No reply", "2026-11-20")])
    add(conn, "Referral", "2026-11-17", [("Interview", "2026-11-21")])  # skips Screening
    add(conn, "", "2026-12-01", [("Withdrawn", "2026-12-02")])  # blank source
    add(conn, "Agency")  # Saved, never applied
    add(conn, "Agency", moves=[("Withdrawn", "2026-10-02")])  # Saved -> Withdrawn
    add(conn, "Job board", "2026-11-30")  # applied, no change since
    add(conn, "Company site", "2026-10-20",
        [("No reply", "2026-10-30"), ("Screening", "2026-11-10")])  # a late reply


# ---------- hand-counted scenario (AC19-AC21) ----------

def test_funnel_counts_ever_reached_and_ended(conn):
    add_scenario(conn)
    assert build_dashboard(conn).funnel == {
        "Applied": 7,  # all but the two Agency applications
        "Screening": 3,  # LinkedIn offer, Referral (via Interview), Company site late reply
        "Interview": 2,
        "Offer": 1,
        "Rejected": 1,
        "Withdrawn": 2,  # blank-source one and the Saved -> Withdrawn one
        "No reply": 1,  # the late reply is now Screening, not No reply
    }


def test_applications_per_week_start_monday_and_fill_empty_weeks(conn):
    add_scenario(conn)
    weekly = build_dashboard(conn).weekly
    assert [(str(week), count) for week, count in zip(weekly["week_start"],
                                                      weekly["applications"])] == [
        ("2026-10-19", 1), ("2026-10-26", 0), ("2026-11-02", 3), ("2026-11-09", 0),
        ("2026-11-16", 1), ("2026-11-23", 0), ("2026-11-30", 2),
    ]


def test_total_rates_and_median_days_to_reply(conn):
    add_scenario(conn)
    dashboard = build_dashboard(conn)
    # Responses: offer, rejected, referral interview, late reply. Not: No reply,
    # withdrawn, no change.
    assert dashboard.total["response_rate"] == "4 of 7"
    assert dashboard.total["interview_rate"] == "2 of 7"
    # Days to first reply: 3, 7, 4, 21 -> median 5.5
    assert dashboard.median_days_to_reply == 5.5
    assert dashboard.median_days_text == "5.5"


def rates(table):
    return {row["group"]: (row["response_rate"], row["interview_rate"])
            for row in table.to_dict("records")}


def test_rates_by_source_with_blank_source_as_unknown(conn):
    add_scenario(conn)
    assert rates(build_dashboard(conn).by_source) == {
        "Company site": ("1 of 1", "0 of 1"),
        "Job board": ("0 of 1", "0 of 1"),
        "LinkedIn": ("2 of 3", "1 of 3"),
        "Referral": ("1 of 1", "1 of 1"),
        "Unknown": ("0 of 1", "0 of 1"),
    }  # Agency has no applied application, so no row


def test_rates_by_month_of_applied_date(conn):
    add_scenario(conn)
    assert rates(build_dashboard(conn).by_month) == {
        "2026-10": ("1 of 1", "0 of 1"),
        "2026-11": ("3 of 5", "2 of 5"),
        "2026-12": ("0 of 1", "0 of 1"),
    }


# ---------- independent SQL recount on a larger set (AC19, AC21) ----------

PATHS = [
    [],
    [("Screening", "2026-11-12")],
    [("Rejected", "2026-11-15")],
    [("Interview", "2026-11-13"), ("Offer", "2026-11-25")],
    [("No reply", "2026-11-30")],
    [("Withdrawn", "2026-11-11")],
    [("Screening", "2026-11-14"), ("Interview", "2026-11-20"), ("Rejected", "2026-11-28")],
]
SOURCES = ["LinkedIn", "Referral", "Job board", ""]


def add_generated(conn, count):
    for n in range(count):
        add(conn, SOURCES[n % len(SOURCES)], f"2026-11-{1 + n % 10:02d}", PATHS[n % len(PATHS)])


def sql_count(conn, sql, *params):
    return conn.execute(sql, params).fetchone()[0]


def test_funnel_and_rates_equal_a_plain_sql_recount(conn):
    add_generated(conn, 30)
    dashboard = build_dashboard(conn)

    def reached(*statuses):
        marks = ",".join("?" * len(statuses))
        return sql_count(conn, "SELECT COUNT(DISTINCT application_id) FROM status_history "
                               f"WHERE to_status IN ({marks})", *statuses)

    assert dashboard.funnel["Applied"] == 30
    assert dashboard.funnel["Screening"] == reached("Screening", "Interview", "Offer")
    assert dashboard.funnel["Interview"] == reached("Interview", "Offer")
    assert dashboard.funnel["Offer"] == reached("Offer")
    for status in ("Rejected", "Withdrawn", "No reply"):
        expected = sql_count(conn, "SELECT COUNT(*) FROM applications WHERE status = ?", status)
        assert dashboard.funnel[status] == expected

    linkedin_responses = sql_count(
        conn,
        "SELECT COUNT(DISTINCT a.id) FROM applications a JOIN status_history h "
        "ON h.application_id = a.id WHERE a.source = 'LinkedIn' "
        "AND h.to_status IN ('Screening', 'Interview', 'Offer', 'Rejected')",
    )
    linkedin_total = sql_count(conn, "SELECT COUNT(*) FROM applications WHERE source = 'LinkedIn'")
    linkedin = dashboard.by_source.set_index("group").loc["LinkedIn"]
    assert linkedin["response_rate"] == f"{linkedin_responses} of {linkedin_total}"


# ---------- 10-or-more rule for percentages (AC22) ----------

def test_total_of_9_shows_counts_only_with_the_note(conn):
    add_generated(conn, 9)
    total = build_dashboard(conn).total
    assert total["applications"] == 9
    assert total["response_percent"] is None and total["interview_percent"] is None
    assert total["note"] == TOO_FEW_NOTE == "Too few applications for a percentage"


def test_total_of_10_shows_a_percentage(conn):
    add_generated(conn, 10)
    total = build_dashboard(conn).total
    # Recount from PATHS by hand: paths 1, 2, 3 and 6 contain a response;
    # paths 3 and 6 reach Interview.
    responses = sum(1 for n in range(10) if n % 7 in (1, 2, 3, 6))
    interviews = sum(1 for n in range(10) if n % 7 in (3, 6))
    assert (total["applications"], total["responses"], total["interviews"]) == (
        10, responses, interviews)
    assert total["response_percent"] == round(100 * responses / 10)
    assert total["interview_percent"] == round(100 * interviews / 10)
    assert total["note"] == ""


@pytest.mark.parametrize(("linkedin_count", "shows_percent"), [(9, False), (10, True)])
def test_rule_applies_to_each_source(conn, linkedin_count, shows_percent):
    for _ in range(linkedin_count):
        add(conn, "LinkedIn", "2026-11-02", [("Screening", "2026-11-06")])
    for _ in range(2):
        add(conn, "Referral", "2026-11-02", [("Screening", "2026-11-06")])
    by_source = build_dashboard(conn).by_source.set_index("group")

    linkedin = by_source.loc["LinkedIn"]
    assert linkedin["response_rate"] == f"{linkedin_count} of {linkedin_count}"
    if shows_percent:
        assert linkedin["response_percent"] == 100 and linkedin["note"] == ""
    else:
        assert pd.isna(linkedin["response_percent"]) and linkedin["note"] == TOO_FEW_NOTE
    # The small source never gets a misleading 100%. In a table a missing percentage is
    # NaN (pandas fills the gap in a number column), so check it with pd.isna.
    assert pd.isna(by_source.loc["Referral", "response_percent"])
    assert by_source.loc["Referral", "note"] == TOO_FEW_NOTE


# ---------- zero and one application (AC23) ----------

def test_zero_applications_give_the_message_and_no_errors(conn):
    dashboard = build_dashboard(conn)
    assert dashboard.message == "No applications yet"
    assert set(dashboard.funnel.values()) == {0}
    assert dashboard.weekly.empty and dashboard.by_source.empty and dashboard.by_month.empty
    assert dashboard.total["response_rate"] == "0 of 0"
    assert dashboard.median_days_to_reply is None
    assert dashboard.median_days_text == NOT_ENOUGH_DATA == "not enough data"


def test_one_saved_application_with_no_history_change(conn):
    add(conn, "LinkedIn")
    dashboard = build_dashboard(conn)
    assert dashboard.message is None
    assert set(dashboard.funnel.values()) == {0}
    assert dashboard.weekly.empty and dashboard.by_source.empty
    assert dashboard.total["response_rate"] == "0 of 0"


def test_one_applied_application(conn):
    add(conn, "LinkedIn", "2026-11-03")
    dashboard = build_dashboard(conn)
    assert dashboard.funnel["Applied"] == 1
    assert dashboard.weekly.to_dict("records") == [
        {"week_start": date(2026, 11, 2), "applications": 1}]
    assert dashboard.total["response_rate"] == "0 of 1"
    assert dashboard.total["note"] == TOO_FEW_NOTE
    assert dashboard.median_days_text == NOT_ENOUGH_DATA


def test_all_applications_in_one_source(conn):
    for day in ("2026-11-02", "2026-11-03", "2026-11-04"):
        add(conn, "Referral", day, [("Interview", "2026-11-10")])
    dashboard = build_dashboard(conn)
    assert rates(dashboard.by_source) == {"Referral": ("3 of 3", "3 of 3")}
    assert dashboard.median_days_text == "7"  # 8, 7 and 6 days


# ---------- recount on the real sample (AC19) ----------

def read_csv(path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_demo_funnel_equals_a_recount_of_the_sample_files():
    """Counted straight from the files in data/sample/, not from the database or reports.py."""
    paths = [[row["status"]] for row in read_csv(demo.APPLICATIONS_FILE)]
    for move in read_csv(demo.MOVES_FILE):
        paths[int(move["application_number"]) - 1].append(move["to_status"])

    def ever_reached(*statuses):
        return sum(1 for path in paths if set(path) & set(statuses))

    expected = {
        "Applied": ever_reached("Applied", "Screening", "Interview", "Offer", "Rejected",
                                "No reply"),
        "Screening": ever_reached("Screening", "Interview", "Offer"),
        "Interview": ever_reached("Interview", "Offer"),
        "Offer": ever_reached("Offer"),
        "Rejected": sum(1 for path in paths if path[-1] == "Rejected"),
        "Withdrawn": sum(1 for path in paths if path[-1] == "Withdrawn"),
        "No reply": sum(1 for path in paths if path[-1] == "No reply"),
    }
    conn, _ = demo.open_database({"DEMO_MODE": "1"}, date(2026, 12, 5))
    assert build_dashboard(conn).funnel == expected
    # The end counts stated in data/sample/README.md.
    assert (expected["Rejected"], expected["Withdrawn"], expected["No reply"]) == (5, 1, 2)
