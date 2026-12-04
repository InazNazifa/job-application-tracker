"""AC27: demo mode loads the made-up sample per session; local mode uses a SQLite file."""

import hashlib
import re
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from jobs import db, demo
from jobs.applications import ApplicationForm, add_application, change_status, history
from jobs.csv_io import delete_all_data
from jobs.followups import due_followups
from jobs.status import STATUSES

TODAY = date(2026, 12, 5)
SAMPLE_FILES = sorted(demo.SAMPLE_DIR.iterdir())


def demo_db(today=TODAY):
    conn, is_demo = demo.open_database({"DEMO_MODE": "1"}, today)
    assert is_demo
    return conn


def all_applications(conn) -> list[dict]:
    return db.export_rows(conn, "export_applications")


def file_hashes() -> dict[str, str]:
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in SAMPLE_FILES}


@pytest.mark.parametrize("env, expected", [
    ({}, True),
    ({"DEMO_MODE": ""}, True),
    ({"JOBS_DB_PATH": "x.db"}, False),
    ({"JOBS_DB_PATH": "  "}, True),
    ({"DEMO_MODE": "1", "JOBS_DB_PATH": "x.db"}, True),
    ({"DEMO_MODE": " Yes "}, True),
    ({"DEMO_MODE": "on"}, True),
    ({"DEMO_MODE": "TRUE"}, True),
    ({"DEMO_MODE": "0"}, False),
    ({"DEMO_MODE": "false"}, False),
    ({"DEMO_MODE": "No"}, False),
    ({"DEMO_MODE": "off"}, False),
    ({"DEMO_MODE": "maybe"}, True),  # unknown word: fall back to the safe rule
])
def test_demo_mode_rule(env, expected):
    assert demo.demo_mode_on(env) is expected


def test_local_db_path_defaults_to_data_private():
    assert demo.local_db_path({}) == demo.ROOT / "data" / "private" / "jobs.db"
    assert demo.local_db_path({"JOBS_DB_PATH": " other.db "}) == Path("other.db")


def test_sample_has_one_person_15_plus_applications_and_every_status():
    conn = demo_db()
    rows = all_applications(conn)
    assert len(rows) == 18
    assert set(Counter(row["status"] for row in rows)) == set(STATUSES)
    resumes = conn.execute("SELECT version_name, text FROM resumes").fetchall()
    assert len(resumes) == 1 and "AINA SAMPEL" in resumes[0]["text"]


def test_one_source_has_at_least_10_applications_that_reached_applied():
    rows = all_applications(demo_db())
    applied = Counter(row["source"] for row in rows if row["status"] != "Saved")
    assert max(applied.values()) >= 10
    assert len(applied) >= 4  # a mix of sources


def test_every_history_is_in_date_order_and_starts_from_nothing():
    conn = demo_db()
    for row in all_applications(conn):
        rows = list(reversed(history(conn, row["id"])))  # oldest first
        assert rows[0]["from_status"] is None
        assert [r["changed_at"] for r in rows] == sorted(r["changed_at"] for r in rows)
        assert rows[-1]["to_status"] == row["status"]
    count = conn.execute("SELECT COUNT(*) FROM status_history").fetchone()[0]
    assert count == 18 + 18  # one first row per application plus 18 sample moves


@pytest.mark.parametrize("today", [TODAY, date(2027, 3, 1), date(2026, 1, 15)])
def test_follow_ups_are_overdue_and_due_today_whatever_the_date(today):
    follow_ups = due_followups(demo_db(today), today)
    assert sorted(item.days_overdue for item in follow_ups.overdue) == [3, 3, 5, 7]
    assert len(follow_ups.due_today) == 1


def test_dates_are_moved_by_the_days_since_the_sample_date():
    first = all_applications(demo_db(date(2026, 12, 15)))[0]
    assert first["applied_date"] == "2026-10-22"  # 2026-10-12 in the file, plus 10 days


def test_a_demo_edit_does_not_change_the_sample_files_and_a_new_session_restores_it():
    before = file_hashes()
    original = all_applications(demo_db())
    conn = demo_db()
    add_application(conn, ApplicationForm(company="Visitor Co", role="Analyst"), "Saved", TODAY)
    change_status(conn, 12, "Screening", TODAY)
    delete_all_data(conn, "DELETE")
    assert db.count_applications(conn) == 0
    assert file_hashes() == before
    assert all_applications(demo_db()) == original


def test_local_mode_keeps_data_in_the_file(tmp_path):
    path = tmp_path / "jobs.db"
    env = {"JOBS_DB_PATH": str(path)}
    conn, is_demo = demo.open_database(env, TODAY)
    assert not is_demo and db.count_applications(conn) == 0  # no sample in local mode
    add_application(conn, ApplicationForm(company="Mine", role="Analyst"), "Saved", TODAY)
    conn.close()
    conn, _ = demo.open_database(env, TODAY)
    assert db.count_applications(conn) == 1
    conn.close()


def test_sample_uses_only_made_up_names_and_reserved_addresses():
    """A guard, not a replacement for reading the files before publishing (AC27)."""
    made_up_words = ("Contoh", "Sampel", "Rekaan", "Example")
    for row in all_applications(demo_db()):
        assert any(word in row["company"] for word in made_up_words), row["company"]
        assert row["link"].startswith("https://example.com/")
    for path in SAMPLE_FILES:
        text = path.read_text(encoding="utf-8")
        for email in re.findall(r"[\w.+-]+@[\w.-]+", text):
            assert email.endswith("@example.com"), (path.name, email)
        for link in re.findall(r"https?://[^\s,\"]+", text):
            assert link.startswith("https://example.com/"), (path.name, link)
