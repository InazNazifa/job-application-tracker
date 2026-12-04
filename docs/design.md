# Design

## Modules

```mermaid
flowchart LR
  UI[app.py<br/>5 pages, screen code only] --> A[applications.py<br/>checks, add, edit, list, status change]
  UI --> F[followups.py<br/>due_followups, mark done, postpone]
  UI --> C[csv_io.py<br/>export, import, delete all]
  UI --> DOC[documents.py<br/>read PDF, DOCX, pasted text]
  UI --> RS[resumes.py<br/>save with unique version name]
  UI --> MT[matching.py<br/>match report, saved result]
  UI --> RP[reports.py<br/>dashboard figures]
  UI --> M[demo.py<br/>demo or local database]
  SCR[scripts/followups_daily.py] --> F
  MT --> SK[skills.py<br/>config/skills.yaml, negation]
  MT --> SIM[similarity.py<br/>TF-IDF overlap]
  C -->|clean_form| A
  M -->|import sample| C
  M -->|replay moves| A
  R[redact.py<br/>placeholders before AI]
  A --> S[status.py<br/>allowed moves]
  F --> A
  A --> D[db.py]
  F --> D
  C --> D
  RS --> D
  MT --> D
  RP --> D
  D --> Q[(sql/schema.sql<br/>sql/queries.sql)]
  D --> DB[(SQLite)]
```

- `app.py` holds screen code only: one function per page and small helpers. Every rule, check
  and figure is in `src/jobs/`, where it is unit-tested without Streamlit.
- `status.py` is the only place allowed moves live; the methodology table is a copy of it.
- `db.py` only runs SQL from `sql/`; all rules are in the modules above it.
- `errors.InputError` is the one error type for refused input; screens show its message.
  `documents.DocumentError` and `skills.SkillsFileError` are shown the same way.
- "Today" is a parameter everywhere, so screens pass the real date and tests a fixed one.
- `csv_io.py` reuses `applications.clean_form` for every imported row, so the Add form and the
  import can never disagree about what is valid. Imported rows are stored as given (the "move to
  Applied" date rule is not applied), so export then import gives back the same applications.
- `redact.py` is ready for the optional AI suggestions; no screen uses it yet.

## Screens

| Page | What it shows | Logic it calls |
|---|---|---|
| Applications | Add form (quick path: company, role, source, status; other fields under "More details"); table with status and source filters and a company/role search; the selected application's details, a status box with only the allowed next statuses, an Edit form, and the history newest first | `applications.add_application`, `list_applications`, `list_message`, `change_status`, `edit_application`, `history` |
| Follow-ups | Overdue (with days overdue) and Due today tables; Mark done; Postpone by 1-30 days | `followups.due_followups`, `mark_done`, `postpone` |
| Match | Pick an application and a resume, Compare: message, matched skills (resume line, job line), missing skills (job line), mentioned but negated, then "Rough text overlap: NN%" with its fixed caption. Add a resume by PDF/DOCX upload or pasted text with a version name | `matching.run_match`, `resumes.save_resume`, `documents.read_resume_file`, `read_pasted_text` |
| Dashboard | Funnel bar chart and ended counts; applications per week bar chart; response and interview rates (total, by source, by month) as counts with a percentage only for groups of 10 or more; median days to reply | `reports.build_dashboard` |
| Settings | AI shown as Off with the switch disabled and an "AI suggestions (optional)" placeholder; what the tool does with the data; limitations; export (two CSV downloads); import with a template and a per-row report; delete all with typed DELETE | `csv_io.*` |

The sidebar on every page shows the page choice, demo or local mode, and "Follow-ups: N overdue"
from `due_followups(...).sidebar_label`.

Screen decisions and the reasons:

- **One connection per browser session** in `st.session_state` (from `demo.open_database`), so
  each demo visitor gets their own in-memory copy of the sample.
- **Reload after every save.** A successful action stores a short message and reruns the page,
  so the tables, the selected application and the sidebar count all show the change. Form
  widgets get a key that changes after every save, so a form never shows stale values from
  before a status change (which could otherwise be saved back over the new dates).
- **`jobs.matching` is imported at start-up.** It imports scikit-learn, which took about 7.5 s
  the first time on the dev machine. Paying it at start keeps every Compare click well under the
  5 s target.
- **The skills dictionary is read once per server process** (`st.cache_resource`). A broken file
  raises an error that is not cached, so a fixed file is used on the next try.
- **Plain-text display.** Stored text only goes into tables, form fields and `st.text`, never
  markdown, so `<script>` or `**bold**` typed by a user is shown exactly as typed.
- **Charts are one colour with values on the bars**, and rates are tables written as counts, so
  nothing depends on colour.

## Module interfaces used by the screens

- `documents.read_resume_file(filename, data) -> str` and `documents.read_pasted_text(text) ->
  str`; both raise `DocumentError`.
- `resumes.save_resume(conn, version_name, text) -> int` (unique name, else `InputError`),
  `list_resumes(conn)` (id, version_name, created_at, newest first, no text),
  `get_resume(conn, resume_id)`.
- `skills.load_skills(path=config/skills.yaml) -> list[Skill]` (raises `SkillsFileError`);
  `skills.detect_skills(text, skills) -> SkillReport` with `found` and `negated`, each
  `{skill: source line}`.
- `matching.run_match(conn, app_id, resume_id, skills) -> MatchReport` with `matched`
  (skill, resume_line, job_line), `missing` (skill, job_line), `negated` (skill, resume_line),
  `similarity` (0-1 or None), `message`, and `overlap_label`. Constants `OVERLAP_CAPTION`,
  `NO_JOB_SKILLS_MESSAGE`, `NO_RESUME_SKILLS_MESSAGE`, `NO_JOB_TEXT_MESSAGE`,
  `NO_RESUME_MESSAGE`, `METHOD_VERSION`.
- `reports.build_dashboard(conn) -> Dashboard` with `message`, `funnel`, `weekly`, `total`,
  `by_source`, `by_month`, `median_days_to_reply`, `median_days_text`. A missing percentage is
  None in `total` and NaN in the tables, so the page tests it with `pd.isna`.

## Follow-up flow

```mermaid
flowchart LR
  M[Move to Applied] -->|follow_up = applied + 7| DB[(applications)]
  E[Edit follow-up date] --> DB
  DB --> DF["due_followups(conn, today)"]
  DF --> P[Follow-ups page: Overdue, Due today]
  DF --> SB[Sidebar: N overdue]
  DF --> SC[scripts/followups_daily.py<br/>output/followups-YYYY-MM-DD.txt]
  P -->|Mark done: clear date, add note| DB
  P -->|Postpone 1-30 days| DB
  C[Move to Offer / Rejected / Withdrawn] -->|clear follow-up| DB
```

One function feeds the page, the sidebar and the daily script, so the three can never disagree.
Rules are in `docs/methodology.md`.

## Demo mode and local mode

```mermaid
flowchart LR
  E{DEMO_MODE / JOBS_DB_PATH} -->|demo| MEM[(new in-memory SQLite per session)]
  E -->|local| FILE[(SQLite file at JOBS_DB_PATH)]
  S[data/sample/ files, dates moved to today] -->|csv_io import, change_status, resume insert| MEM
```

The demo loads the sample through the same import and status-change functions a user's data
goes through, so the demo shows real behaviour and a broken sample file fails loudly at load.
Sample dates are stored as if today were 2026-12-05 and moved by the days since then at load, so
the demo always has overdue and due-today follow-ups. The other option, storing day offsets,
would make the sample file unusable as an example import file.
