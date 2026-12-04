# Methodology

## Status moves

Statuses: Saved, Applied, Screening, Interview, Offer, Rejected, Withdrawn, No reply.
Allowed moves are defined only in `src/jobs/status.py` (`ALLOWED_MOVES`, requirements
Assumption 6). This table is a copy of it; `tests/test_status.py` checks the code against the
requirements.

| From | Allowed next statuses |
|---|---|
| Saved | Applied, Withdrawn |
| Applied | Screening, Interview, Offer, Rejected, Withdrawn, No reply |
| Screening | Interview, Offer, Rejected, Withdrawn, No reply |
| Interview | Offer, Rejected, Withdrawn, No reply |
| No reply | Screening, Interview, Rejected, Withdrawn (a late reply) |
| Offer | Withdrawn (offer declined) |
| Rejected | none (final) |
| Withdrawn | none (final) |

Any other move, including staying on the same status or going back to an earlier stage, is
refused with a message listing the allowed next statuses, and neither the application nor its
history changes. A wrong move is explained in the notes; history is never rewritten.

A new application can start at any status (for example one added after an interview was already
booked). Its first history row is from nothing to that status.

## Status history

Every add writes one `status_history` row (`from_status` empty). Every accepted move writes one
row with the old status, the new status and the date. The history is read newest first (by date,
then by row id for changes on the same day).

## Date rules

"Today" is always passed in by the caller (the app passes the real date; tests pass a fixed date),
never read from the clock inside the logic.

| Event | applied_date | follow_up_date |
|---|---|---|
| Move to Applied | set to today if empty | applied_date + 7 days |
| Add with status Applied | set to today if empty | applied_date + 7 days, unless the user typed one |
| Move to Offer, Rejected or Withdrawn | unchanged | cleared |
| Edit | must not be more than 1 day after today | must be on or after applied_date |

## Follow-up rules

`followups.due_followups(conn, today)` is the single function behind the Follow-ups page, the
sidebar count and the daily script, so they always agree.

- Listed: status is Applied, Screening or Interview **and** follow_up_date is on or before today.
- Never listed: Saved, Offer, Rejected, Withdrawn, No reply, or no follow-up date.
- Split: **Overdue** (follow-up date before today, with days overdue = today minus follow-up
  date) and **Due today** (follow-up date equals today). Both oldest first, then by id.
- Sidebar: the overdue count, shown as "N overdue" ("0 overdue" when none). Due-today items are
  not counted as overdue.
- **Mark done:** clears follow_up_date and adds the line "Followed up on YYYY-MM-DD" to the notes.
- **Postpone:** follow_up_date becomes today + N days, N a whole number from 1 to 30. Zero,
  negative, decimal or non-numeric input is refused with a message.

Fixed-date test (AC7): with today 2026-12-05, a follow-up on 2026-12-04 is overdue by 1 day, on
2026-12-05 is due today, and on 2026-12-06 is not listed.
