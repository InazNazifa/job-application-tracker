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
  UI --> R[redact.py<br/>placeholders before AI]
  UI --> AI[ai.py<br/>prompt, call_model, reply checks]
  AI --> SK
  AI --> D
  EV[scripts/run_evals.py<br/>ai_eval.py] --> AI
  SCR[scripts/followups_daily.py] --> F
  MT --> SK[skills.py<br/>config/skills.yaml, negation]
  MT --> SIM[similarity.py<br/>TF-IDF overlap]
  C -->|clean_form| A
  M -->|import sample| C
  M -->|replay moves| A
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
- `ai.py` holds all AI logic; `call_model` is the only function that talks to the provider,
  and `anthropic` is imported inside it only, so the app runs without the package.

## Screens

| Page | What it shows | Logic it calls |
|---|---|---|
| Applications | Add form (quick path: company, role, source, status; other fields under "More details"); table with status and source filters and a company/role search; the selected application's details, a status box with only the allowed next statuses, an Edit form, and the history newest first | `applications.add_application`, `list_applications`, `list_message`, `change_status`, `edit_application`, `history` |
| Follow-ups | Overdue (with days overdue) and Due today tables; Mark done; Postpone by 1-30 days | `followups.due_followups`, `mark_done`, `postpone` |
| Match | Pick an application and a resume, Compare: message, matched skills (resume line, job line), missing skills (job line), mentioned but negated, then "Rough text overlap: NN%" with its fixed caption. Then "AI wording suggestions (optional)": the saved example (demo, no key or switch off) or the live flow (see AI flow below). Add a resume by PDF/DOCX upload or pasted text with a version name | `matching.run_match`, `resumes.save_resume`, `documents.read_resume_file`, `read_pasted_text`, `redact.redact`, `ai.ai_status`, `ai.neutralise`, `ai.suggest`, `ai.record_feedback`, `ai.example_output` |
| Dashboard | Funnel bar chart and ended counts; applications per week bar chart; response and interview rates (total, by source, by month) as counts with a percentage only for groups of 10 or more; median days to reply | `reports.build_dashboard` |
| Settings | "AI suggestions (optional)": the AI switch (Off by default, enabled only in local mode with a key, otherwise disabled with "No API key found"; with a key but no `anthropic` package, a warning that it is not installed), "AI: Off/On", the "AI can be wrong" warning; what the tool does with the data; limitations; export (two CSV downloads); import with a template and a per-row report; delete all with typed DELETE | `ai.has_api_key`, `ai.package_installed`, `csv_io.*` |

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

- `redact.redact(text) -> Redaction` with `text` and `counts` per kind (EMAIL, PHONE, ADDRESS,
  ID, LINK).
- `ai.ai_status(switch_on, env_path=None) -> (available, message)`: message "No API key found"
  with no key, `SWITCH_OFF_MESSAGE` with a key but the switch off, "" when available.
  `ai.has_api_key()` gives the key check alone. Neither ever returns the key.
- `ai.suggest(conn, resume_text, job_text, skills, provider=None) -> AIResult`. Sends the given
  texts (the ones the user confirmed), writes one `ai_log` row, checks the reply. Refuses empty,
  non-text or over 40,000-character input with `InputError` giving the actual count (nothing
  sent, nothing logged). The
  provider defaults to `ai.call_model`, looked up at call time, so a test can replace
  `ai.call_model` for the whole app.
- `AIResult`: `suggestions` (kept: `source_line`, `suggested_text`, `reason`), `dropped`
  (`suggestion`, `reason`, `detail`), `no_evidence`, `message` (plain failure text or None),
  `label`, `log_id`, `all_dropped` (the reply had suggestions and every one failed the checks)
  and `dropped_summary()`, for example "1 suggestion dropped: adds a number or year not in its
  quoted line (1)." `Dropped.explanation()` adds what was not found, for example "adds a skill
  not in its quoted line: Tableau".
- `ai.package_installed()`: whether the optional `anthropic` package can be imported (checked
  with `importlib.util.find_spec`, not imported), so Settings can say it is missing.
- `ai.record_feedback(conn, log_id, accepted, rejected)` saves the Accept and Reject totals.
- `ai.example_output(skills) -> (pair, AIResult)`: the saved demo reply through the same checks,
  labelled "Example output (saved, not a live AI call)"; never calls the provider, logs nothing.
- `ai.neutralise(text)` turns `<<<` and `>>>` into `(((` and `)))`.

## AI flow (Match page)

```mermaid
flowchart TD
  C[Compare] --> G{"demo mode, or ai_status(switch) not available?"}
  G -->|yes| EX["example_output: saved reply, same checks, labelled; provider never called"]
  G -->|no| P[Prepare the text to send]
  P --> R1["Step 1: redact.redact on resume and job text, counts per kind"]
  R1 --> R2["Step 2: neutralise markers, show the exact text in two editable boxes"]
  R2 --> R3["Step 3: tick 'I have checked this text and want to send it'"]
  R3 -->|Cancel| N[Nothing sent, nothing logged]
  R3 -->|Send| S["ai.suggest(confirmed text): one ai_log row, one call_model request"]
  S --> V["reply checks: schema, quote in resume, no new skill or number"]
  V --> RES["kept suggestions with Accept / Reject, dropped count and reasons"]
  RES -->|Accept| CB[Copy box on the page only]
  RES -->|Accept / Reject| L["record_feedback: counts in ai_log"]
```

Decisions and the reasons:

- **Neutralised before the preview, not after.** `build_user_message` changes `<<<`/`>>>` so a
  job posting cannot close a marker (AC36). The page does that change before showing the text,
  so the boxes hold exactly what will be sent. If the user types `<<<` or `>>>` back in, Send is
  refused with a message rather than silently changing the confirmed text (AC33).
- **The comparison is kept in the session** (`st.session_state.match`), because ticking the box
  or clicking Accept reruns the page. A new Compare, another application or resume, or Delete
  all clears it and the AI state with it.
- **The switch value is kept in `st.session_state.ai_on`**, not in a widget key, because
  Streamlit forgets widget values when the page that holds them is not shown.
- **Accept never writes to `resumes` or `applications`.** It adds the text to a copy box
  (`st.code`, which has a copy button) and updates the counts in `ai_log`. Suggestion text is
  shown with `st.text` and `st.code`, never as markdown, because it comes from outside.
- **Demo mode is checked on its own**, not only through the switch, so the hosted demo cannot
  call the provider even if a key were set there (AC39).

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
