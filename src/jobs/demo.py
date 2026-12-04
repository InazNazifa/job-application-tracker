"""Demo mode or local mode (AC27): which database the app opens and what goes in it.

- Demo mode: a new in-memory SQLite database for each browser session, loaded with the
  made-up sample through the normal CSV import and status-change functions. Visitor edits
  live only in that session; a new session (or a restart) starts again from the sample.
  Nothing is written to disk.
- Local mode: a SQLite file that keeps the data between runs.

Rule: DEMO_MODE=1/true/yes/on forces demo mode and DEMO_MODE=0/false/no/off forces local
mode. If DEMO_MODE is not set, demo mode is on unless JOBS_DB_PATH is set. So a hosted copy
with no settings is safe by default: it never stores a visitor's data on disk.

The sample dates are written as if today were SAMPLE_TODAY. At load every date is moved
forward by the days between SAMPLE_TODAY and the real today, so the demo always has overdue
and due-today follow-ups.
"""

import csv
import sqlite3
from collections.abc import Mapping
from datetime import date, timedelta
from pathlib import Path

from jobs import csv_io, db
from jobs.applications import change_status

ROOT = Path(__file__).resolve().parents[2]
SAMPLE_DIR = ROOT / "data" / "sample"
APPLICATIONS_FILE = SAMPLE_DIR / "applications.csv"
MOVES_FILE = SAMPLE_DIR / "status_moves.csv"
RESUME_FILE = SAMPLE_DIR / "resume_demo.txt"
DEFAULT_DB_PATH = ROOT / "data" / "private" / "jobs.db"
SAMPLE_TODAY = date(2026, 12, 5)
DEMO_RESUME_NAME = "Demo resume (made up)"
_ON = {"1", "true", "yes", "on"}
_OFF = {"0", "false", "no", "off"}


def demo_mode_on(env: Mapping[str, str]) -> bool:
    flag = env.get("DEMO_MODE", "").strip().lower()
    if flag in _ON:
        return True
    if flag in _OFF:
        return False
    return not env.get("JOBS_DB_PATH", "").strip()


def local_db_path(env: Mapping[str, str]) -> Path:
    return Path(env.get("JOBS_DB_PATH", "").strip() or DEFAULT_DB_PATH)


def shift_date(iso_text: str, days: int) -> str:
    """Move an ISO date by `days`; an empty cell stays empty."""
    if not iso_text:
        return iso_text
    return (date.fromisoformat(iso_text) + timedelta(days=days)).isoformat()


def read_sample_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def shifted_applications_csv(days: int) -> bytes:
    """The sample applications file with its dates moved by `days`, ready to import."""
    rows = read_sample_csv(APPLICATIONS_FILE)
    for row in rows:
        row["applied_date"] = shift_date(row["applied_date"], days)
        row["follow_up_date"] = shift_date(row["follow_up_date"], days)
    return csv_io.to_csv_bytes(csv_io.TEMPLATE_FIELDS, rows)


def load_demo_data(conn: sqlite3.Connection, today: date) -> None:
    """Import the sample applications, replay their later status moves and add the sample
    resume. Going through the normal import and status functions means the demo shows what
    the app really does, and a broken sample file fails loudly instead of loading half."""
    days = (today - SAMPLE_TODAY).days
    data = shifted_applications_csv(days)
    result = csv_io.import_applications_csv(conn, APPLICATIONS_FILE.name, data, today)
    if result.rejected:
        first = result.rejected[0]
        raise ValueError(f"Sample row {first.row_number} was rejected: {first.reason}")
    for move in read_sample_csv(MOVES_FILE):
        app_id = result.new_ids[int(move["application_number"]) - 1]
        moved_on = date.fromisoformat(shift_date(move["changed_at"], days))
        change_status(conn, app_id, move["to_status"], moved_on)
    with conn:
        db.insert_resume(conn, DEMO_RESUME_NAME, RESUME_FILE.read_text(encoding="utf-8"))


def open_database(env: Mapping[str, str], today: date) -> tuple[sqlite3.Connection, bool]:
    """(connection, demo mode?) for one app session."""
    if demo_mode_on(env):
        conn = db.connect(":memory:")
        load_demo_data(conn, today)
        return conn, True
    return db.connect(local_db_path(env)), False
