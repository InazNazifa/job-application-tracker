# Controls

## Input checks (applications)

All checks are in `src/jobs/applications.py` and `src/jobs/followups.py`. A refused input raises
`jobs.errors.InputError` (a `ValueError`) whose message is plain language and names the field;
nothing is saved. Writes that touch two tables (application plus history row) run in one
transaction, so a failure leaves neither.

| Field | Check | Message (example) |
|---|---|---|
| Company, Role | required, text, up to 200 characters | "Company is required." |
| Location | text, up to 200 characters | "Location is too long (...)" |
| Source | empty or one of LinkedIn, Company site, Referral, Job board, Agency, Other | "Unknown source 'Facebook'. Choose one of: ..." |
| Link | empty or starts with `http://` / `https://`; up to 2,000 characters | "Link must start with http:// or https://." |
| Job description | up to 20,000 characters | "Job description is too long (20,001 characters, limit 20,000)." |
| Notes | up to 20,000 characters | "Notes is too long (...)" |
| Applied date | real date, `YYYY-MM-DD` or `DD/MM/YYYY`; not more than 1 day after today | "Applied date cannot be more than 1 day in the future." |
| Follow-up date | real date; on or after applied date | "Follow-up date must be on or after the applied date." |
| Status | one of the eight statuses; a change must be an allowed move | "Cannot move from Saved to Offer. Allowed next statuses: Applied, Withdrawn." |
| Postpone days | whole number 1-30 | "Postpone by a whole number of days from 1 to 30." |
| Any text field | must be text (not a number or other type) | "Company must be text." |

The database repeats the status and source lists as `CHECK` constraints, as a second line of
defence.

## Stored text and SQL

Text such as `<script>alert(1)</script>` or `x'); DROP TABLE applications;--` is stored exactly
as typed (tested). SQL is parameterised throughout: every query is in `sql/queries.sql` and every
value goes in through a `:name` placeholder, never by building SQL text (code review of
`src/jobs/db.py`). Search uses `instr`, not `LIKE`, so `%` and `_` are plain characters.

## No network

The core makes no network calls. Every test runs with outbound connections and DNS lookups
blocked by an autouse fixture in `tests/conftest.py`; any attempt fails the test, even if the code
caught the error. Loopback (127.0.0.1) stays open because Python on Windows builds
`socket.socketpair()` with it. A test imports every `jobs` module with `anthropic` made
unimportable (AC28).
