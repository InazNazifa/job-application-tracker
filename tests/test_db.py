import sqlite3

import pytest

from jobs import db


def table_columns(conn, table):
    return [row["name"] for row in conn.execute(f"PRAGMA table_info({table})")]


def test_all_five_tables_exist_from_the_start(conn):
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"applications", "status_history", "resumes", "match_results", "ai_log"} <= tables


def test_columns_match_the_plan_data_model(conn):
    assert table_columns(conn, "applications") == ["id", *db.APPLICATION_COLUMNS]
    assert table_columns(conn, "status_history") == [
        "id", "application_id", "from_status", "to_status", "changed_at"]
    assert table_columns(conn, "resumes") == ["id", "version_name", "text", "created_at"]
    assert table_columns(conn, "match_results") == [
        "id", "application_id", "resume_id", "matched", "missing", "similarity",
        "method_version", "created_at"]


def test_ai_log_has_no_column_for_resume_job_or_suggestion_text(conn):
    assert table_columns(conn, "ai_log") == [
        "id", "created_at", "prompt_version", "model", "input_chars", "accepted_count",
        "rejected_count"]


def test_schema_can_run_twice(conn):
    db.init_schema(conn)
    assert db.count_applications(conn) == 0


def test_schema_refuses_an_unknown_status(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO applications (company, role, status) VALUES ('A', 'B', 'Hired')")


def test_every_named_query_is_loaded():
    assert {"insert_application", "update_application", "list_applications",
            "insert_history", "history_newest_first", "follow_ups_on_or_before"} <= set(db.QUERIES)


def test_file_database_keeps_data_after_reopening(tmp_path):
    path = tmp_path / "sub" / "jobs.db"
    first = db.connect(path)
    with first:
        first.execute("INSERT INTO applications (company, role, status) VALUES ('A', 'B', 'Saved')")
    first.close()
    second = db.connect(path)
    assert db.count_applications(second) == 1
    second.close()
