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

## Resume file and pasted-text checks

All in `src/jobs/documents.py`; every problem raises `DocumentError` with a plain message, the
Match page shows it and nothing is saved. Checks on the raw bytes run before any parser sees the
file.

| Check | Message (example) |
|---|---|
| Empty file | "The file is empty." |
| Over 5 MB (also refused by Streamlit's `maxUploadSize = 5` in `.streamlit/config.toml`) | "The file is larger than 5 MB. Upload a smaller file." |
| Extension other than `.pdf` / `.docx` | "Only .pdf and .docx files can be read." |
| Content does not match the extension (for example an `.exe` renamed `.pdf`) | "The file content does not match its .pdf extension. It may be a different type of file that was renamed." |
| Password-protected PDF, or `.docx` saved as an OLE container (password or old `.doc`) | "This PDF is password-protected. Remove the password or paste the text instead." |
| Damaged PDF or DOCX | "This PDF is damaged and cannot be read." |
| PDF with no text layer (scanned) | "No text found, this may be a scanned image. Paste the text instead." |
| Pasted text empty, under 50 or over 100,000 characters | "The pasted text is too short (under 50 characters). Paste the whole resume." |
| Version name empty, over 100 characters or already used | "A resume named 'v1' already exists. Choose another version name." |

## Stored text and SQL

Text such as `<script>alert(1)</script>` or `x'); DROP TABLE applications;--` is stored exactly
as typed (tested). On screen, stored text (company, role, notes, job text, resume and job
lines) is shown only in tables, form fields and `st.text`, never in markdown or HTML, so it is
displayed exactly as typed and never run (`app.py`; tested through the Add form in
`tests/test_app.py`). Messages that the app shows with formatting are fixed text, not user text. SQL is parameterised throughout: every query is in `sql/queries.sql` and every
value goes in through a `:name` placeholder, never by building SQL text (code review of
`src/jobs/db.py`). Search uses `instr`, not `LIKE`, so `%` and `_` are plain characters.

## No network

The core makes no network calls. The only outbound call in the whole app is the optional AI
request, made by `ai.call_model` after the user confirms the text (see Responsible AI below).
Every test runs with outbound connections and DNS lookups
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
| Extension is not `.csv` | "'a.xlsx' is not a .csv file. Please upload a CSV file." In the app, Streamlit's uploader refuses another extension first with its own message ("Invalid file extension ... Allowed: ..."); this check still guards the logic |
| Over 5 MB (5 x 1024 x 1024 bytes) | "The file is over the 5 MB limit (5.01 MB)." The size is in the same unit as the limit and rounded up, so a file just over the limit never shows as 5.00 MB |
| Empty, or only blank lines | "The file is empty." |
| Contains NUL bytes (a program, image or zip renamed `.csv`) | "The file does not look like a text CSV (it contains binary data)." |
| Not UTF-8 and not Windows-1252 text | "The file does not look like a text CSV (unreadable characters)." |
| Not valid CSV (for example a field over 131,072 characters) | "The file could not be read as CSV (...)." |
| Header is one column holding `;` (a semicolon-separated file) | "This file seems to use semicolons (;) between values. Save it as comma-separated CSV and try again." |
| Missing `company`, `role` or `status` column | "The file is missing these columns: ..." |
| Header only | "The file has a header row but no data rows." |

The Import button stays disabled, with the caption "Choose a CSV file to enable Import.", until
a file is chosen. Each data row is then checked with the same function as the Add form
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
"Nothing was deleted. Type exactly DELETE (capital letters, no spaces) to confirm." The five
deletes run as one transaction (`BEGIN ... COMMIT` in `sql/queries.sql`), so either every table is emptied or none.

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

## Responsible AI (optional suggestions, AC31-AC39)

- **Off by default, user's own key.** AI runs only in local mode, with `ANTHROPIC_API_KEY` set
  in the environment or `.env` (git-ignored), AND the Settings switch on. With no key the switch
  is disabled with "No API key found". The hosted demo has no key and checks demo mode on its
  own, so it never calls the provider; it shows a saved example labelled "Example output
  (saved, not a live AI call)" (AC39, tested with a provider that fails the test if called).
- **Key handling.** The key is read only inside `ai.py` (`_api_key`), used only by
  `call_model`. `has_api_key`/`ai_status` return a yes/no and a message, never the key. It is
  not in any result, message, log row, export or page: tests search the result, the whole
  database file and every text element of the Match and Settings pages for a fake key.
- **Redaction preview, then confirmation (AC32, AC33).** Step 1 redacts the resume and the job
  text and shows how many of each kind were replaced. Step 2 shows the exact text that will be
  sent, in two editable boxes (marker strings already neutralised, so what is shown is what is
  sent). Step 3: Send stays disabled until the user ticks "I have checked this text and want to
  send it". Cancel sends nothing and logs nothing. Whatever is in the boxes at Send is sent,
  exactly; if the user types `<<<` or `>>>` back in, Send is refused with a message instead of
  changing the text. Tested with a fake provider: Cancel gives zero calls; Send gives one call
  containing the edited text exactly and none of the demo resume's email, phone or IC.
- **No content in the log (AC38).** `ai_log` has only created_at, prompt_version, model,
  input_chars, accepted_count, rejected_count. A test checks the column list and searches the
  database file for resume and suggestion sentences.
- **Prompt injection (AC36).** The job text and resume go between markers, marker strings in
  the text are broken up, and the prompt says text inside the markers is data. A reply that
  obeys anyway is dropped when it adds a skill or number not in its quoted line (AC35). Limit:
  an obeyed instruction that adds neither (for example praise) is not caught by the checks; the
  user's Accept is the safety net.
- **Unsupported claims (AC35).** Each suggestion must quote a line of the confirmed resume and
  may not add a dictionary skill or a number. The page states how many were dropped and why,
  and lists each dropped one with its reason in a "Dropped suggestions" expander (never with
  Accept).
  Limits are in `docs/methodology.md` (numbers written as words, skills not in the dictionary).
- **Human in the loop (AC37).** Every suggestion is labelled "AI suggestion, can be wrong,
  check every line" with Accept and Reject. Nothing changes the saved resume or the application;
  Accept only adds the text to a copy box on the page. Tested: after a run, and after an Accept,
  the `resumes` and `applications` tables are unchanged.
- **Failures (AC34).** Every provider failure (key rejected, rate limit, retired model, server
  error, other refused request, 30-second timeout, no connection, refusal) and every bad reply
  (invalid JSON, wrong schema) becomes a plain message and no suggestions; the rest of the page
  keeps working. At most one retry (SDK `max_retries=1`).
- **Tests never call the provider.** `suggest` and the app get a fake provider, `call_model` is
  tested against a fake `anthropic` module, and the network is blocked in every test (AC28).
- **Spend.** A monthly spend limit at the provider is the user's own step (`docs/deployment.md`).

## Screens (app.py)

- Every action that can fail shows the logic's plain message (`InputError`, `DocumentError`,
  `SkillsFileError`) with `st.error` or `st.warning`; a refused input saves nothing. A broken
  `config/skills.yaml` gives a message on the Match page, not a crash.
- The status box offers only the allowed next statuses; the logic checks the move again.
- Uploads (resume, CSV) are limited to 5 MB by `.streamlit/config.toml` and checked again by the
  readers. In demo mode the upload sections show "Use sample files only. This demo shares a
  public server."
- "Delete all my data" runs only when the typed word is exactly `DELETE`; anything else shows
  "Nothing was deleted..." and changes nothing.
- The AI switch on Settings is Off by default and can be turned on only in local mode with a
  key; otherwise it is disabled ("No API key found", or a demo note). See Responsible AI below.
- `.streamlit/config.toml` turns off Streamlit's usage statistics.

## Daily follow-up script

`scripts/followups_daily.py` reads the database and writes one text file in `output/`
(git-ignored, as it holds company and role names). It checks that the database file exists before
opening it, so a wrong path never creates a new empty database; a missing or unreadable database
gives a message and exit code 1. No email and no network.
