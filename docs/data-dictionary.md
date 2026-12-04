# Data dictionary

Database: SQLite, created by `sql/schema.sql` (run by `jobs.db.connect`). All five tables of the
plan's data model exist from the first version, so later features never need a migration.
Queries live in `sql/queries.sql`.

Conventions: dates are ISO text `YYYY-MM-DD`; an empty date is `NULL`. Text is stored exactly as
typed, apart from spaces at the start and end being removed.

## applications

One row per job application.

| Column | Type | Meaning | Allowed values | Source |
|---|---|---|---|---|
| id | INTEGER PK | Row id | auto | database |
| company | TEXT, not null | Employer | 1-200 characters, required | Add/Edit form |
| role | TEXT, not null | Job title | 1-200 characters, required | Add/Edit form |
| location | TEXT, not null | Where the job is | 0-200 characters (default empty) | Add/Edit form |
| source | TEXT, not null | Where the job was found | empty, `LinkedIn`, `Company site`, `Referral`, `Job board`, `Agency`, `Other` (CHECK) | Add/Edit form |
| link | TEXT, not null | Job posting address | empty, or starts with `http://` / `https://`; up to 2,000 characters | Add/Edit form |
| job_text | TEXT, not null | Job description text | 0-20,000 characters | Add/Edit form (pasted) |
| applied_date | TEXT | Date the application was sent | ISO date, not more than 1 day after today; `NULL` until applied | form (`YYYY-MM-DD` or `DD/MM/YYYY`), or set to today on the move to Applied |
| status | TEXT, not null | Current stage | `Saved`, `Applied`, `Screening`, `Interview`, `Offer`, `Rejected`, `Withdrawn`, `No reply` (CHECK) | starting status on Add; then only `applications.change_status` |
| follow_up_date | TEXT | When to chase this application | ISO date on or after applied_date, or `NULL` | form; applied_date + 7 days on the move to Applied; cleared by Offer, Rejected, Withdrawn and by "mark done"; today + 1-30 days by "postpone" |
| notes | TEXT, not null | Free notes | 0-20,000 characters | form; "Followed up on YYYY-MM-DD" lines added by "mark done" |

Index: `follow_up_date` (Follow-ups list).

## status_history

One row per status change. Never edited; emptied only by "delete all".

| Column | Type | Meaning | Allowed values | Source |
|---|---|---|---|---|
| id | INTEGER PK | Row id; orders changes made on the same day | auto | database |
| application_id | INTEGER, FK applications, not null | Which application | existing id (deleted with it) | `applications.py` |
| from_status | TEXT | Status before the change | a status, or `NULL` for the first row (the application was created) | `applications.py` |
| to_status | TEXT, not null | Status after the change | a status | `applications.py` |
| changed_at | TEXT, not null | Date of the change | ISO date | the "today" passed to the add or change |

Index: `application_id`.

## resumes

Saved resume texts. Added from the Match page.

| Column | Type | Meaning | Allowed values | Source |
|---|---|---|---|---|
| id | INTEGER PK | Row id | auto | database |
| version_name | TEXT, not null, unique | Name the user gives this version | 1-100 characters, outer spaces removed, unique (case-sensitive, so `v1` and `V1` are two names) | resume form |
| text | TEXT, not null | Extracted or pasted resume text, unchanged | text | PDF/DOCX extraction or paste |
| created_at | TEXT, not null | When saved (UTC) | `YYYY-MM-DD HH:MM:SS` | database default |

## match_results

One saved resume-to-posting comparison, written by the Compare button on the Match page. A
comparison with no required skill writes no row. Evidence lines are not stored; they are
recomputed from the saved texts when the page is shown.

| Column | Type | Meaning | Allowed values | Source |
|---|---|---|---|---|
| id | INTEGER PK | Row id | auto | database |
| application_id | INTEGER, FK applications, not null | The posting compared | existing id | Match page |
| resume_id | INTEGER, FK resumes, not null | The resume compared | existing id | Match page |
| matched | TEXT, not null | Required skills found in the resume | JSON list of canonical skill names, in the order the job text asks for them | matcher |
| missing | TEXT, not null | Required skills not found | JSON list of canonical skill names, same order | matcher |
| similarity | REAL | Rough text overlap (not a hiring score) | 0 to 1, or `NULL` | TF-IDF cosine |
| method_version | TEXT, not null | Version of the matching method | `skills-dictionary+tfidf-v1` | matcher |
| created_at | TEXT, not null | When saved (UTC) | `YYYY-MM-DD HH:MM:SS` | database default |

## ai_log

One row per AI request actually sent (optional feature), written by `ai.suggest` before the
call, so a call that then fails is logged too. No row for input refused before sending, for a
cancelled preview or for the demo's saved example. Counts only: there is deliberately no column
that could hold resume, job or suggestion text (AC38).

| Column | Type | Meaning | Allowed values | Source |
|---|---|---|---|---|
| id | INTEGER PK | Row id | auto | database |
| created_at | TEXT, not null | When the call was made (UTC) | `YYYY-MM-DD HH:MM:SS` | database default |
| prompt_version | TEXT, not null | Prompt file version used: `ai.PROMPT_VERSION`, also the file name in `prompts/` | for example `suggestions-v1` | AI module |
| model | TEXT, not null | Model name: `ai.MODEL` | for example `claude-opus-5-5` | AI module |
| input_chars | INTEGER, not null | Characters of everything sent: system prompt plus user message | 0 or more | AI module |
| accepted_count | INTEGER, not null | Suggestions the user accepted; 0 when written, then updated by `ai.record_feedback` after each Accept or Reject click | 0 or more | Match page |
| rejected_count | INTEGER, not null | Suggestions the user rejected (suggestions dropped by the checks are not counted); 0 when written, updated as above | 0 or more | Match page |

## CSV files (export and import)

Made by `src/jobs/csv_io.py`. UTF-8 with a byte-order mark (so Excel shows non-English text
correctly), comma separated, header in row 1, an empty cell for an empty (`NULL`) value.

### Applications export (`applications.csv`)

Columns, in this order: `id, company, role, location, source, link, job_text, applied_date,
status, follow_up_date, notes`. One row per application, in id order; meanings as in the
`applications` table above. Any text starting with `=`, `+`, `-`, `@`, tab or carriage return
gets a `'` in front so a spreadsheet shows it as text (see `docs/controls.md`).

### Status history export (`status_history.csv`)

Columns: `id, application_id, from_status, to_status, changed_at`. One row per
`status_history` row, in id order. Export only: it is not imported.

### Import file and template

Columns: `company, role, location, source, link, job_text, applied_date, status,
follow_up_date, notes` (the template is this header row only). Header names are matched after
trimming spaces and ignoring case, in any order. `company`, `role` and `status` columns are
required; other template columns may be left out. An `id` column (as in an export) is ignored:
imported rows get new ids. Any other column is ignored and listed in the import result.
Values are separated by commas; a semicolon-separated file is refused with its own message.
The Settings page shows the date rule next to the template: "Dates: YYYY-MM-DD, or DD/MM/YYYY
(day first)." So `05/12/2026` is 5 December 2026, never 12 May.

| Column | Required in each row | Allowed values |
|---|---|---|
| company, role | yes | 1-200 characters |
| status | yes | one of the eight statuses |
| source | no | empty or one of the six sources |
| link | no | empty or starts with `http://` / `https://` |
| applied_date, follow_up_date | no | `YYYY-MM-DD` or `DD/MM/YYYY`; same date rules as the Add form |
| location, job_text, notes | no | same length limits as the Add form |

A leading `'` added by the export is removed again on import, so an exported file imports back
unchanged.

## Sample data (`data/sample/`)

All made up by hand (one made-up person, 18 made-up applications, made-up job texts and resume);
source, licence and file list in `data/sample/README.md`. Loaded only in demo mode
(`src/jobs/demo.py`).

| File | Columns | Loaded by |
|---|---|---|
| `applications.csv` | the import columns above | `csv_io.import_applications_csv`, after moving every date |
| `status_moves.csv` | `application_number` (1 = first data row of `applications.csv`), `to_status`, `changed_at` (ISO date) | `applications.change_status`, one call per row, in file order |
| `resume_demo.txt` | plain text | inserted into `resumes` as "Demo resume (made up)" |

Dates in the files are written as if today were 2026-12-05; at load every date is moved by
(today minus 2026-12-05) days, so overdue and due-today follow-ups always exist.

## Skills dictionary (`config/skills.yaml`)

Input, edited by hand. Top-level key `skills:`, a list of entries:

| Field | Type | Required | Meaning |
|---|---|---|---|
| name | text | yes | Canonical skill name shown in the app; unique (case-insensitive) |
| synonyms | list of text | no | Other spellings that resolve to `name` |
| case_sensitive | true/false | no, default false | Match only the exact capitals; for names that are also ordinary words. Names of 1-2 characters are always case-sensitive |

## Labelled skill passages (`evals/skills_labelled.yaml`)

Made-up evaluation data for AC18. Keys `dev:` and `holdout:`, each a list of passages:

| Field | Type | Meaning |
|---|---|---|
| id | text | d01... for dev, h01... for hold-out |
| text | text | Made-up resume or job-text passage (may span lines) |
| skills | list of skill names | Skills the passage claims or asks for, by meaning |
| negated | list of skill names | Skills mentioned only in negated form (optional) |
| tags | list | `short-name`, `negation` (optional; used for set counts) |

Source and licence: written for this project, all made up, same licence as the repository.

## Daily follow-up file (`output/followups-YYYY-MM-DD.txt`)

Written by `scripts/followups_daily.py`; git-ignored. Plain UTF-8 text: a title line with the
date, then an `Overdue (N)` block and a `Due today (N)` block, one line per item:
`- company | role | follow-up date YYYY-MM-DD | N days overdue` (the days part only when overdue).
With nothing due, the line `No follow-ups due today`. One file per day; a rerun replaces it.
