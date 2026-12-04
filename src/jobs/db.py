"""All database access. SQL lives in sql/schema.sql and sql/queries.sql; every value goes
in through a :name placeholder, so text a user types can never change a query."""

import re
import sqlite3
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"
APPLICATION_COLUMNS = ("company", "role", "location", "source", "link", "job_text",
                       "applied_date", "status", "follow_up_date", "notes")


def load_queries() -> dict[str, str]:
    """Read sql/queries.sql into {name: sql} using its "-- name: <name>" lines."""
    text = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
    queries = {}
    # Split before each "-- name:" line; the first piece is the file's header comment.
    for block in re.split(r"^-- name: ", text, flags=re.MULTILINE)[1:]:
        name, _, sql = block.partition("\n")
        queries[name.strip()] = sql.strip()
    return queries


QUERIES = load_queries()


def connect(path: str | Path) -> sqlite3.Connection:
    """Open (or create) the database and make sure all tables exist. Use ':memory:' in tests."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    # Streamlit reruns a session's script on different threads, one run at a time, so the
    # connection kept in the session must be usable from any thread.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # rows can be read by column name
    conn.execute("PRAGMA foreign_keys = ON")
    init_schema(conn)
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Run sql/schema.sql. It is a fixed file in the repo, with no user input in it."""
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))


def insert_application(conn: sqlite3.Connection, values: dict) -> int:
    """Insert one application (a dict with every APPLICATION_COLUMNS key); return its id."""
    cursor = conn.execute(QUERIES["insert_application"], values)
    return cursor.lastrowid


def update_application(conn: sqlite3.Connection, app_id: int, values: dict) -> None:
    """Overwrite every column of one application with `values`."""
    conn.execute(QUERIES["update_application"], {**values, "id": app_id})


def get_application(conn: sqlite3.Connection, app_id: int) -> dict | None:
    row = conn.execute(QUERIES["get_application"], {"id": app_id}).fetchone()
    return dict(row) if row else None


def list_applications(
    conn: sqlite3.Connection, status: str | None, source: str | None, search: str
) -> list[dict]:
    rows = conn.execute(
        QUERIES["list_applications"], {"status": status, "source": source, "search": search}
    )
    return [dict(row) for row in rows]


def count_applications(conn: sqlite3.Connection) -> int:
    return conn.execute(QUERIES["count_applications"]).fetchone()[0]


def insert_history(
    conn: sqlite3.Connection,
    app_id: int,
    from_status: str | None,
    to_status: str,
    changed_at: str,
) -> None:
    conn.execute(
        QUERIES["insert_history"],
        {"application_id": app_id, "from_status": from_status, "to_status": to_status,
         "changed_at": changed_at},
    )


def history_newest_first(conn: sqlite3.Connection, app_id: int) -> list[dict]:
    rows = conn.execute(QUERIES["history_newest_first"], {"application_id": app_id})
    return [dict(row) for row in rows]


def follow_ups_on_or_before(conn: sqlite3.Connection, today_iso: str) -> list[dict]:
    """Applications with a follow-up date on or before `today_iso`, oldest first."""
    rows = conn.execute(QUERIES["follow_ups_on_or_before"], {"today": today_iso})
    return [dict(row) for row in rows]


def export_rows(conn: sqlite3.Connection, query_name: str) -> list[dict]:
    """Every row of 'export_applications' or 'export_history', in id order."""
    return [dict(row) for row in conn.execute(QUERIES[query_name])]


def application_keys(conn: sqlite3.Connection) -> list[dict]:
    return [dict(row) for row in conn.execute(QUERIES["application_keys"])]


def insert_resume(conn: sqlite3.Connection, version_name: str, text: str) -> int:
    """Insert one resume; return its id. A duplicate version name raises IntegrityError."""
    cursor = conn.execute(QUERIES["insert_resume"], {"version_name": version_name, "text": text})
    return cursor.lastrowid


def delete_all(conn: sqlite3.Connection) -> None:
    """Empty every table in one transaction (the BEGIN ... COMMIT is in the SQL)."""
    conn.executescript(QUERIES["delete_all"])


def get_resume(conn: sqlite3.Connection, resume_id: int) -> dict | None:
    row = conn.execute(QUERIES["get_resume"], {"id": resume_id}).fetchone()
    return dict(row) if row else None


def list_resumes(conn: sqlite3.Connection) -> list[dict]:
    """Saved resumes without their text, newest first."""
    return [dict(row) for row in conn.execute(QUERIES["list_resumes"])]


def insert_match_result(conn: sqlite3.Connection, values: dict) -> int:
    cursor = conn.execute(QUERIES["insert_match_result"], values)
    return cursor.lastrowid


def applications_for_report(conn: sqlite3.Connection) -> list[dict]:
    return [dict(row) for row in conn.execute(QUERIES["applications_for_report"])]


def all_history(conn: sqlite3.Connection) -> list[dict]:
    """Every status change, grouped by application, oldest first."""
    return [dict(row) for row in conn.execute(QUERIES["all_history"])]


def insert_ai_log(conn: sqlite3.Connection, prompt_version: str, model: str,
                  input_chars: int) -> int:
    """One row per AI call: counts only, never any text (AC38). Return its id."""
    cursor = conn.execute(
        QUERIES["insert_ai_log"],
        {"prompt_version": prompt_version, "model": model, "input_chars": input_chars},
    )
    return cursor.lastrowid


def update_ai_log_counts(conn: sqlite3.Connection, log_id: int, accepted: int,
                         rejected: int) -> None:
    conn.execute(
        QUERIES["update_ai_log_counts"],
        {"id": log_id, "accepted": accepted, "rejected": rejected},
    )
