"""Write today's follow-up list to a text file, so it can be read without opening the app
(AC42, AC43).

Run from anywhere:  python scripts/followups_daily.py [--db PATH] [--output-dir DIR]

Reads the local database (--db, else JOBS_DB_PATH, else data/private/jobs.db) and writes
output/followups-YYYY-MM-DD.txt. Running it again on the same day replaces that day's file.
It uses followups.due_followups, the same function as the Follow-ups page and the sidebar
count, so the file and the page always list the same items. No email and no network.
"""

import argparse
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # lets the script run without installing the package

from jobs import db
from jobs.demo import local_db_path
from jobs.followups import FollowUpItem, FollowUps, due_followups

OUTPUT_DIR = ROOT / "output"
NONE_DUE = "No follow-ups due today"


class DatabaseProblem(Exception):
    """The database file is missing or unreadable. The message is for the user."""


def item_line(item: FollowUpItem) -> str:
    line = f"- {item.company} | {item.role} | follow-up date {item.follow_up_date}"
    if item.days_overdue:
        unit = "day" if item.days_overdue == 1 else "days"
        line += f" | {item.days_overdue} {unit} overdue"
    return line


def report_text(due: FollowUps, today: date) -> str:
    lines = [f"Follow-ups for {today.isoformat()}", ""]
    if not due.overdue and not due.due_today:
        lines.append(NONE_DUE)
    for title, items in (("Overdue", due.overdue), ("Due today", due.due_today)):
        if items:
            lines.append(f"{title} ({len(items)})")
            lines.extend(item_line(item) for item in items)
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def read_followups(db_path: Path, today: date) -> FollowUps:
    # Check first: db.connect would otherwise create a new, empty database at a wrong path.
    if not db_path.is_file():
        raise DatabaseProblem(f"No database found at {db_path}. Open the app in local mode "
                              "first, or give the right file with --db or JOBS_DB_PATH.")
    try:
        conn = db.connect(db_path)
        try:
            return due_followups(conn, today)
        finally:
            conn.close()
    except sqlite3.DatabaseError as problem:
        raise DatabaseProblem(f"Cannot read the database at {db_path} ({problem}).") from None


def write_followups_file(db_path: Path, output_dir: Path, today: date) -> Path:
    """Write the day's file and return its path. Raises DatabaseProblem if the database is
    missing or unreadable, before any file is written."""
    due = read_followups(db_path, today)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"followups-{today.isoformat()}.txt"
    path.write_text(report_text(due, today), encoding="utf-8")  # replaces an earlier run's file
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write today's follow-up list to a file.")
    parser.add_argument("--db", type=Path, default=local_db_path(os.environ),
                        help="SQLite database file (default: JOBS_DB_PATH or "
                             "data/private/jobs.db)")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR,
                        help="folder for the file (default: output/ in the repository)")
    args = parser.parse_args(argv)
    try:
        path = write_followups_file(args.db, args.output_dir, date.today())
    except DatabaseProblem as problem:
        print(f"Error: {problem}", file=sys.stderr)
        return 1
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
