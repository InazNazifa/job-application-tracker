"""Dashboard figures (AC19-AC23): funnel, applications per week, response and interview
rates by source and by month, and median days to reply.

Definitions (requirements US6 and Assumption 8):
- An application has applied when its history reaches Applied or any status that can only
  come after applying (Screening, Interview, Offer, Rejected, No reply). Saved is not
  applied, and Saved -> Withdrawn never applied. Rate denominators count applied only.
- A response is reaching Screening, Interview, Offer or Rejected. Withdrawn and No reply
  are not responses.
- Days to reply is the date of the first response minus applied_date.
- A percentage is shown only for a group of 10 or more applications.
"""

import sqlite3
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from jobs import db

MIN_FOR_PERCENT = 10
TOO_FEW_NOTE = "Too few applications for a percentage"
NO_APPLICATIONS_MESSAGE = "No applications yet"
NOT_ENOUGH_DATA = "not enough data"
UNKNOWN = "Unknown"  # shown for a blank source or a missing applied date

FUNNEL_STAGES = ("Applied", "Screening", "Interview", "Offer")
# A stage counts as reached when the history holds it or a status that comes after it, so
# Applied -> Interview also counts as reaching Screening and the funnel never widens.
REACHED_BY = {
    "Applied": {"Applied", "Screening", "Interview", "Offer", "Rejected", "No reply"},
    "Screening": {"Screening", "Interview", "Offer"},
    "Interview": {"Interview", "Offer"},
    "Offer": {"Offer"},
}
ENDED_STATUSES = ("Rejected", "Withdrawn", "No reply")
RESPONSE_STATUSES = {"Screening", "Interview", "Offer", "Rejected"}

FACT_COLUMNS = ["id", "source", "status", "applied_date", "month", "responded",
                "days_to_reply", *FUNNEL_STAGES]
RATE_COLUMNS = ["group", "applications", "responses", "response_rate", "response_percent",
                "interviews", "interview_rate", "interview_percent", "note"]


@dataclass
class Dashboard:
    message: str | None  # "No applications yet" when the register is empty
    funnel: dict[str, int]  # stage or ended status -> number of applications
    weekly: pd.DataFrame  # week_start (Monday), applications
    total: dict  # one rate row (see RATE_COLUMNS) for all applied applications
    by_source: pd.DataFrame  # one rate row per source
    by_month: pd.DataFrame  # one rate row per month of applied date (YYYY-MM)
    median_days_to_reply: float | None
    median_days_text: str  # the median as text ("4", "4.5"), or "not enough data"


def build_dashboard(conn: sqlite3.Connection) -> Dashboard:
    facts = application_facts(conn)
    applied = facts[facts["Applied"].astype(bool)]
    median = median_days_to_reply(applied)
    return Dashboard(
        message=NO_APPLICATIONS_MESSAGE if facts.empty else None,
        funnel=funnel(facts),
        weekly=applications_per_week(facts),
        total=rate_row("All", applied),
        by_source=rates_by(applied, "source"),
        by_month=rates_by(applied, "month"),
        median_days_to_reply=median,
        median_days_text=NOT_ENOUGH_DATA if median is None else f"{median:g}",
    )


def application_facts(conn: sqlite3.Connection) -> pd.DataFrame:
    """One row per application with what every dashboard figure needs."""
    history_by_app: dict[int, list[dict]] = {}
    for row in db.all_history(conn):
        history_by_app.setdefault(row["application_id"], []).append(row)

    rows = []
    for app in db.applications_for_report(conn):
        history = history_by_app.get(app["id"], [])
        reached = {row["to_status"] for row in history}
        applied_date = date.fromisoformat(app["applied_date"]) if app["applied_date"] else None
        row = {
            "id": app["id"],
            "source": app["source"] or UNKNOWN,
            "status": app["status"],
            "applied_date": applied_date,
            "month": applied_date.strftime("%Y-%m") if applied_date else UNKNOWN,
            "responded": bool(reached & RESPONSE_STATUSES),
            "days_to_reply": days_to_reply(history, applied_date),
        }
        for stage in FUNNEL_STAGES:
            row[stage] = bool(reached & REACHED_BY[stage])
        rows.append(row)
    return pd.DataFrame(rows, columns=FACT_COLUMNS)


def days_to_reply(history: list[dict], applied_date: date | None) -> int | None:
    """Days from applied_date to the first response, or None if there is none.

    Only real moves count (from_status is set). The first history row is written when the
    application is added, so its date is the day it was entered, not the day of a reply.
    """
    if applied_date is None:
        return None
    for row in history:  # oldest first
        if row["from_status"] is not None and row["to_status"] in RESPONSE_STATUSES:
            return (date.fromisoformat(row["changed_at"][:10]) - applied_date).days
    return None


def funnel(facts: pd.DataFrame) -> dict[str, int]:
    """How many applications ever reached each stage, and how many ended in each closed
    or stalled status (their current status)."""
    counts = {stage: int(facts[stage].sum()) for stage in FUNNEL_STAGES}
    for status in ENDED_STATUSES:
        counts[status] = int((facts["status"] == status).sum())
    return counts


def applications_per_week(facts: pd.DataFrame) -> pd.DataFrame:
    """Applications per week by applied date, weeks starting Monday, empty weeks as 0."""
    mondays = [day - timedelta(days=day.weekday()) for day in facts["applied_date"].dropna()]
    if not mondays:
        return pd.DataFrame({"week_start": [], "applications": []})
    counts = Counter(mondays)
    weeks = []
    week = min(mondays)
    while week <= max(mondays):
        weeks.append(week)
        week += timedelta(days=7)
    return pd.DataFrame({"week_start": weeks, "applications": [counts[w] for w in weeks]})


def rates_by(applied: pd.DataFrame, column: str) -> pd.DataFrame:
    """One rate row per value of `column` ("source" or "month"), sorted by that value."""
    rows = [rate_row(name, group) for name, group in applied.groupby(column)]
    return pd.DataFrame(rows, columns=RATE_COLUMNS)


def rate_row(group_name: str, applied: pd.DataFrame) -> dict:
    """Response and interview counts for one group of applied applications. Interview
    includes Offer, since an offer comes after (or instead of) an interview."""
    applications = len(applied)
    responses = int(applied["responded"].sum())
    interviews = int(applied["Interview"].sum())
    return {
        "group": group_name,
        "applications": applications,
        "responses": responses,
        "response_rate": f"{responses} of {applications}",
        "response_percent": percent(responses, applications),
        "interviews": interviews,
        "interview_rate": f"{interviews} of {applications}",
        "interview_percent": percent(interviews, applications),
        "note": "" if applications >= MIN_FOR_PERCENT else TOO_FEW_NOTE,
    }


def percent(count: int, total: int) -> int | None:
    """Whole-number percentage, or None for a group too small to show one (AC22)."""
    if total < MIN_FOR_PERCENT:
        return None
    return round(100 * count / total)


def median_days_to_reply(applied: pd.DataFrame) -> float | None:
    days = applied["days_to_reply"].dropna()
    if days.empty:
        return None
    return float(days.median())
