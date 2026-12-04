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

## Redaction (before any AI request)

`redact.redact(text)` returns the redacted text and how many of each kind were replaced (shown in
the preview). Rules run in this order, so the digits inside a link or email are never read as a
phone number, and a 12-digit IC is never read as a phone:

| Order | Kind | Placeholder | What is matched | Examples (tested) |
|---|---|---|---|---|
| 1 | Link | `[LINK]` | `http://`, `https://` or `www.` up to the next space; or a lower-case domain with a common ending (`.com`, `.net`, `.org`, `.io`, `.my`, `.dev`, `.me`, `.co`, `.uk`, `.ai`, `.app`) followed by a path. A full stop, comma or bracket at the end is left outside. | `https://example.com/jobs/101`, `www.example.com/aina`, `linkedin.com/in/aina-sampel` |
| 2 | Email | `[EMAIL]` | name characters, `@`, a domain with a dot | `aina.sampel@example.com`, `AINA+jobs@mail.example.co.uk`, `a_s-1@sub.example.my` |
| 3 | ID | `[ID]` | Malaysian IC `YYMMDD-PB-NNNN` or 12 digits in a row; passport-like 1-2 capital letters then 6-9 digits (not `RM` followed by digits) | `990101-00-1234`, `990101001234`, `A12345678`, `K1234567`, `AB123456789` |
| 4 | Phone | `[PHONE]` | starts with `+` and a country code, `(+60)`, or a leading `0`; then digit groups each after at most one space, dot or dash, brackets allowed; **9 or more digits** in total | `+60 12-345 6789`, `012-3456789`, `(+60) 12 3456789`, `03-1234 5678`, `+44 20 7946 0958`, `+1 (415) 555-0132`, `+60123456789`, `012.345.6789`, `07-123 4567` |
| 5 | Address | `[ADDRESS]` | a Jalan / Jln / Lorong / Lrg / Taman / Tmn / Persiaran / Lebuh name (with an optional house number before it) up to the next comma or line end; a 5-digit postcode followed by capitalised words; a number, 1-3 capitalised words and a street word (Street, St, Road, Rd, Avenue, Ave, Lane, Drive, Close, Way, Boulevard) | `12, Jalan Contoh 3/1`, `No. 5 Lorong Sampel 2`, `Taman Sampel Jaya`, `47300 Petaling Jaya`, `221B Baker Street`, `1600 Main Road` |

**Kept (tested):** years (`2021`, `2019-2021`, `Q3 2021`), `3 years`, `RM 5,000`, `RM500000`, ISO
and day-first dates, `01-01-2021` (8 digits, under the phone minimum), percentages, `ISO 27001`,
`PL-300`, and skill names with dots or slashes (`Node.js/React`, `ASP.NET/C#`).

**Not detected (stated limit):** personal names, employer and school names, and anything outside
the formats above (for example a phone number with no leading `0` or `+`, or an address without
one of the listed street words). The sample resume shows this: after redaction "AINA SAMPEL" and
"Contoh Shared Services" are still there. This is why the user must read and confirm the exact
text before anything is sent (AC33). Over-redaction is possible (for example a purchase order
number like `PO123456` is replaced as an ID); that is the safer error.

**Speed:** each pattern starts a match only where a run of its characters starts, and the house
number has at most four parts, so a 40,000-character run of a repeated pattern is redacted in
well under a second (measured 2026-12-05; the test allows 2 seconds). An earlier version
took over 10 seconds on such input.
