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

## CSV export: formula escaping

A spreadsheet runs a cell that starts with `=`, `+`, `-` or `@` as a formula, which can open
links or run commands (CSV injection). On export, any text value starting with one of these, or
with a tab or carriage return, gets a `'` in front, so it shows as plain text. Tested with a
company named `=HYPERLINK("http://x","y")`. The database keeps the text exactly as typed; only
the exported file is changed, and the import removes the `'` again.

## CSV import checks

All in `src/jobs/csv_io.py`. A problem with the whole file raises `InputError` and saves
nothing:

| Check | Message (example) |
|---|---|
| Extension is not `.csv` | "'a.xlsx' is not a .csv file. Please upload a CSV file." |
| Over 5 MB | "The file is over the 5 MB limit (5.00 MB)." |
| Empty, or only blank lines | "The file is empty." |
| Contains NUL bytes (a program, image or zip renamed `.csv`) | "The file does not look like a text CSV (it contains binary data)." |
| Not UTF-8 and not Windows-1252 text | "The file does not look like a text CSV (unreadable characters)." |
| Not valid CSV (for example a field over 131,072 characters) | "The file could not be read as CSV (...)." |
| Missing `company`, `role` or `status` column | "The file is missing these columns: ..." |
| Header only | "The file has a header row but no data rows." |

Each data row is then checked with the same function as the Add form
(`applications.clean_form`), plus a required, known status. A bad row is not saved and is
listed with its spreadsheet row number (header = row 1) and the first problem found, for
example "Applied date must be a real date like 2026-12-05 or 05/12/2026.". A row with the same
company, role and applied date (trimmed, ignoring case) as an existing application, or as an
earlier row of the same file, is skipped and listed as a duplicate. Duplicates count as rejected,
so `rows_ok + rows_rejected` always equals the number of data rows: no row is lost silently. The
good rows are saved in one transaction, each with a first history row.

## Delete all my data

`csv_io.delete_all_data(conn, confirmation)` empties every table (applications, status_history,
resumes, match_results, ai_log) only if the confirmation is exactly `DELETE`. Anything else,
including `delete`, `DELETE ` with a space, or nothing, deletes nothing and returns the message
"Nothing was deleted. Type DELETE in capital letters to confirm." The five deletes run as one
transaction (`BEGIN ... COMMIT` in `sql/queries.sql`), so either every table is emptied or none.

## Demo privacy

Rule in `src/jobs/demo.py`: `DEMO_MODE` = 1/true/yes/on forces demo mode, 0/false/no/off forces
local mode; when it is empty or another word, demo mode is on unless `JOBS_DB_PATH` is set. So a
hosted copy with no settings never writes a visitor's data to disk.

- Demo mode opens a new in-memory database for each session and loads only the made-up sample
  from `data/sample/`. Visitor edits and uploads stay in that session; a new session or a restart
  starts again from the sample. The sample files are only read, never written (tested: after an
  add, a status change and delete-all in a demo session, the files' SHA-256 hashes are
  unchanged and a new session has the full sample again).
- The sample contains only made-up names. A test checks that every company uses one of the
  made-up words (Contoh, Sampel, Rekaan, Example) and that every email and link in the sample
  files is on `example.com`; this is a guard, and the files are still read before publishing.
- Local mode keeps real data in the SQLite file at `JOBS_DB_PATH` (default
  `data/private/jobs.db`). `data/private/` and `*.db` are git-ignored.

## Redaction before AI (best effort)

`src/jobs/redact.py` removes emails, phone numbers, address lines, Malaysian IC and
passport-like numbers, and web links before any text could be sent to the optional AI service,
replacing each with `[EMAIL]`, `[PHONE]`, `[ADDRESS]`, `[ID]` or `[LINK]`. Rules and the tested
formats are in `docs/methodology.md`.

**Limit:** personal names and employer names are not detected and stay in the text, as does
anything in a format the rules do not cover. Redaction is a best effort (requirements
Assumption 5); the safety net is the mandatory preview, where the user reads, can edit and must
confirm the exact text before it is sent (AC33). The app's Settings page states this limit
(AC30).
