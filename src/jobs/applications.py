"""The application register: add, edit, list, filter, search and status changes, with the
input checks (AC1-AC6). Every refused input raises InputError and saves nothing.

"today" is always passed in, never read from the clock here, so tests can fix the date.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from jobs import db
from jobs.errors import InputError
from jobs.status import CLOSED_STATUSES, check_move, check_status

SOURCES = ("LinkedIn", "Company site", "Referral", "Job board", "Agency", "Other")
FOLLOW_UP_DAYS = 7  # default follow-up delay after applying (Assumption 7)
MAX_JOB_TEXT = 20_000  # AC2
MAX_SHORT_TEXT = 200  # company, role, location: generous for a name, stops pasted essays
MAX_LINK = 2_000
MAX_NOTES = 20_000
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y")  # ISO, or day-first (Assumption 14)

EMPTY_MESSAGE = "No applications yet. Add one above or import a CSV on Settings."
# The demo has no load button: its sample comes back with a new browser session.
EMPTY_DEMO_MESSAGE = ("No applications yet. Add one above, or reload the page (a new browser "
                      "session) to get the sample data back.")
NO_MATCH_MESSAGE = "No applications match"


@dataclass
class ApplicationForm:
    """What the user types in the Add or Edit form. Status is not here: it is set when the
    application is added and changed only through change_status."""

    company: str
    role: str
    source: str = ""
    location: str = ""
    link: str = ""
    job_text: str = ""
    applied_date: str | date | None = None
    follow_up_date: str | date | None = None
    notes: str = ""


# ---------- input checks ----------

def clean_text(value, label: str, max_chars: int) -> str:
    """Return the text with outer spaces removed. Inner text is kept exactly as typed."""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise InputError(f"{label} must be text.")
    value = value.strip()
    if len(value) > max_chars:
        raise InputError(f"{label} is too long ({len(value):,} characters, limit {max_chars:,}).")
    return value


def parse_date(value, label: str) -> date | None:
    """Accept a date, 'YYYY-MM-DD' or 'DD/MM/YYYY'. Blank means no date."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):  # a datetime is also a date; keep the day only
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except ValueError:
                pass
    raise InputError(f"{label} must be a real date like 2026-12-05 or 05/12/2026.")


def check_link(link: str) -> None:
    if link and not link.lower().startswith(("http://", "https://")):
        raise InputError("Link must start with http:// or https://.")


def check_source(source: str) -> None:
    if source and source not in SOURCES:
        raise InputError(f"Unknown source '{source}'. Choose one of: {', '.join(SOURCES)}.")


def check_dates(applied: date | None, follow_up: date | None, today: date) -> None:
    if applied and applied > today + timedelta(days=1):
        raise InputError("Applied date cannot be more than 1 day in the future.")
    if applied and follow_up and follow_up < applied:
        raise InputError("Follow-up date must be on or after the applied date.")


def clean_form(form: ApplicationForm, today: date) -> dict:
    """Check every field and return the values ready for the database (dates as ISO text)."""
    company = clean_text(form.company, "Company", MAX_SHORT_TEXT)
    if not company:
        raise InputError("Company is required.")
    role = clean_text(form.role, "Role", MAX_SHORT_TEXT)
    if not role:
        raise InputError("Role is required.")
    source = clean_text(form.source, "Source", MAX_SHORT_TEXT)
    check_source(source)
    link = clean_text(form.link, "Link", MAX_LINK)
    check_link(link)
    applied = parse_date(form.applied_date, "Applied date")
    follow_up = parse_date(form.follow_up_date, "Follow-up date")
    check_dates(applied, follow_up, today)
    return {
        "company": company,
        "role": role,
        "location": clean_text(form.location, "Location", MAX_SHORT_TEXT),
        "source": source,
        "link": link,
        "job_text": clean_text(form.job_text, "Job description", MAX_JOB_TEXT),
        "applied_date": iso(applied),
        "follow_up_date": iso(follow_up),
        "notes": clean_text(form.notes, "Notes", MAX_NOTES),
    }


def iso(day: date | None) -> str | None:
    return day.isoformat() if day else None


# ---------- date rules (AC6) ----------

def dates_after_move(to_status: str, values: dict, today: date) -> dict:
    """Return applied_date and follow_up_date after moving to `to_status`."""
    applied, follow_up = values["applied_date"], values["follow_up_date"]
    if to_status == "Applied":
        applied = applied or today.isoformat()
        follow_up = iso(date.fromisoformat(applied) + timedelta(days=FOLLOW_UP_DAYS))
    elif to_status in CLOSED_STATUSES:
        follow_up = None
    return {"applied_date": applied, "follow_up_date": follow_up}


# ---------- register ----------

def add_application(
    conn: sqlite3.Connection, form: ApplicationForm, status: str, today: date
) -> int:
    """Save a new application and its first history row; return the new id.

    Starting as Applied follows the same date rule as moving to Applied, except that a
    follow-up date the user typed is kept.
    """
    check_status(status)
    values = clean_form(form, today)
    typed_follow_up = values["follow_up_date"]
    values.update(dates_after_move(status, values, today))
    if typed_follow_up and status not in CLOSED_STATUSES:
        values["follow_up_date"] = typed_follow_up
    # The applied date may have just been set to today, so check the pair again.
    check_dates(parse_date(values["applied_date"], "Applied date"),
                parse_date(values["follow_up_date"], "Follow-up date"), today)
    values["status"] = status
    with conn:  # both rows or neither
        app_id = db.insert_application(conn, values)
        db.insert_history(conn, app_id, None, status, today.isoformat())
    return app_id


def get_application(conn: sqlite3.Connection, app_id: int) -> dict:
    application = db.get_application(conn, app_id)
    if application is None:
        raise InputError(f"Application {app_id} was not found.")
    return application


def form_from_application(application: dict) -> ApplicationForm:
    """Pre-fill the Edit form from a saved application."""
    return ApplicationForm(
        company=application["company"],
        role=application["role"],
        source=application["source"],
        location=application["location"],
        link=application["link"],
        job_text=application["job_text"],
        applied_date=application["applied_date"],
        follow_up_date=application["follow_up_date"],
        notes=application["notes"],
    )


def edit_application(
    conn: sqlite3.Connection, app_id: int, form: ApplicationForm, today: date
) -> None:
    """Save the edited fields. The status and its history are not touched here."""
    current = get_application(conn, app_id)
    values = clean_form(form, today)
    values["status"] = current["status"]
    with conn:
        db.update_application(conn, app_id, values)


def change_status(conn: sqlite3.Connection, app_id: int, to_status: str, today: date) -> None:
    """Move an application to a new status and record it in the history (AC4-AC6).
    A refused move raises InputError before anything is written."""
    current = get_application(conn, app_id)
    check_move(current["status"], to_status)
    values = {key: current[key] for key in db.APPLICATION_COLUMNS}
    values.update(dates_after_move(to_status, values, today))
    values["status"] = to_status
    with conn:
        db.update_application(conn, app_id, values)
        db.insert_history(conn, app_id, current["status"], to_status, today.isoformat())


def list_applications(
    conn: sqlite3.Connection, status: str | None = None, source: str | None = None,
    search: str = "",
) -> list[dict]:
    """Applications for the table, newest first. None (or "") means no filter (AC3)."""
    search = clean_text(search, "Search", MAX_SHORT_TEXT)
    return db.list_applications(conn, status or None, source or None, search)


def list_message(conn: sqlite3.Connection, shown: list[dict], is_demo: bool) -> str | None:
    """The message to show instead of an empty table, or None when there are rows."""
    if shown:
        return None
    if db.count_applications(conn) > 0:
        return NO_MATCH_MESSAGE
    return EMPTY_DEMO_MESSAGE if is_demo else EMPTY_MESSAGE


def history(conn: sqlite3.Connection, app_id: int) -> list[dict]:
    """Status changes of one application, newest first (AC5)."""
    return db.history_newest_first(conn, app_id)
