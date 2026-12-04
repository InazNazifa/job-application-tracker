"""Follow-ups (AC7-AC9). due_followups() is the one function that feeds the Follow-ups
page, the sidebar overdue count and the daily follow-up script, so all three always agree.

"today" is always passed in, never read from the clock here.
"""

import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta

from jobs import db
from jobs.applications import get_application
from jobs.errors import InputError
from jobs.status import FOLLOW_UP_STATUSES

MIN_POSTPONE_DAYS = 1
MAX_POSTPONE_DAYS = 30


@dataclass
class FollowUpItem:
    id: int
    company: str
    role: str
    status: str
    follow_up_date: str  # ISO date
    days_overdue: int  # 0 when due today


@dataclass
class FollowUps:
    overdue: list[FollowUpItem] = field(default_factory=list)
    due_today: list[FollowUpItem] = field(default_factory=list)

    @property
    def overdue_count(self) -> int:
        return len(self.overdue)

    @property
    def sidebar_label(self) -> str:
        return f"{self.overdue_count} overdue"


def due_followups(conn: sqlite3.Connection, today: date) -> FollowUps:
    """Applied, Screening or Interview applications with a follow-up date on or before
    today, split into overdue and due today, oldest first."""
    result = FollowUps()
    for row in db.follow_ups_on_or_before(conn, today.isoformat()):
        if row["status"] not in FOLLOW_UP_STATUSES:
            continue
        days_overdue = (today - date.fromisoformat(row["follow_up_date"])).days
        item = FollowUpItem(row["id"], row["company"], row["role"], row["status"],
                            row["follow_up_date"], days_overdue)
        if days_overdue > 0:
            result.overdue.append(item)
        else:
            result.due_today.append(item)
    return result


def mark_done(conn: sqlite3.Connection, app_id: int, today: date) -> None:
    """Clear the follow-up date and add "Followed up on <date>" as a new line in the notes."""
    application = get_application(conn, app_id)
    note = f"Followed up on {today.isoformat()}"
    application["notes"] = f"{application['notes']}\n{note}" if application["notes"] else note
    application["follow_up_date"] = None
    with conn:
        db.update_application(conn, app_id, application)


def postpone(conn: sqlite3.Connection, app_id: int, days, today: date) -> str:
    """Move the follow-up date to today + `days` (1-30) and return the new ISO date."""
    days = parse_postpone_days(days)
    application = get_application(conn, app_id)
    application["follow_up_date"] = (today + timedelta(days=days)).isoformat()
    with conn:
        db.update_application(conn, app_id, application)
    return application["follow_up_date"]


def parse_postpone_days(days) -> int:
    """Whole days from 1 to 30. Takes an int or digits typed as text."""
    message = (f"Postpone by a whole number of days from {MIN_POSTPONE_DAYS} "
               f"to {MAX_POSTPONE_DAYS}.")
    # Going through str() refuses 2.5 and True instead of quietly turning them into 2 and 1.
    try:
        number = int(str(days).strip())
    except ValueError:
        raise InputError(message) from None
    if not MIN_POSTPONE_DAYS <= number <= MAX_POSTPONE_DAYS:
        raise InputError(message)
    return number
