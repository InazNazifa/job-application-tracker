"""Statuses and the only place where allowed status moves are defined (AC4).
The table is copied into docs/methodology.md; keep the two in step."""

from jobs.errors import InputError

STATUSES = ("Saved", "Applied", "Screening", "Interview", "Offer", "Rejected", "Withdrawn",
            "No reply")

# Requirements Assumption 6. Rejected and Withdrawn are final; there is no move back to an
# earlier stage (a wrong move is explained in the notes, history is never rewritten).
ALLOWED_MOVES = {
    "Saved": ("Applied", "Withdrawn"),
    "Applied": ("Screening", "Interview", "Offer", "Rejected", "Withdrawn", "No reply"),
    "Screening": ("Interview", "Offer", "Rejected", "Withdrawn", "No reply"),
    "Interview": ("Offer", "Rejected", "Withdrawn", "No reply"),
    "No reply": ("Screening", "Interview", "Rejected", "Withdrawn"),  # a late reply
    "Offer": ("Withdrawn",),  # the offer was declined
    "Rejected": (),
    "Withdrawn": (),
}

# Only these statuses are followed up (Assumption 7).
FOLLOW_UP_STATUSES = ("Applied", "Screening", "Interview")
# Moving to one of these clears the follow-up date (AC6).
CLOSED_STATUSES = ("Offer", "Rejected", "Withdrawn")


def check_status(status: str) -> None:
    if status not in STATUSES:
        raise InputError(f"Unknown status '{status}'. Choose one of: {', '.join(STATUSES)}.")


def check_move(from_status: str, to_status: str) -> None:
    """Raise InputError unless from_status -> to_status is an allowed move."""
    check_status(to_status)
    allowed = ALLOWED_MOVES[from_status]
    if to_status in allowed:
        return
    if allowed:
        choices = f"Allowed next statuses: {', '.join(allowed)}."
    else:
        choices = f"{from_status} is final, so no further move is allowed."
    raise InputError(f"Cannot move from {from_status} to {to_status}. {choices}")
