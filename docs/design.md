# Design

## Modules (so far)

```mermaid
flowchart LR
  UI[app.py screens, issue 9] --> A[applications.py<br/>checks, add, edit, list, status change]
  UI --> F[followups.py<br/>due_followups, mark done, postpone]
  UI --> C[csv_io.py<br/>export, import, delete all]
  C -->|clean_form| A
  C --> D
  UI --> M[demo.py<br/>demo or local database]
  M -->|import sample| C
  M -->|replay moves| A
  R[redact.py<br/>placeholders before AI, issue 14]
  A --> S[status.py<br/>allowed moves]
  F --> A
  A --> D[db.py]
  F --> D
  D --> Q[(sql/schema.sql<br/>sql/queries.sql)]
  D --> DB[(SQLite)]
```

- `status.py` is the only place allowed moves live; the methodology table is a copy of it.
- `db.py` only runs SQL from `sql/`; all rules are in the modules above it.
- `errors.InputError` is the one error type for refused input; screens show its message.
- "Today" is a parameter everywhere, so screens pass the real date and tests a fixed one.
- `csv_io.py` reuses `applications.clean_form` for every imported row, so the Add form and the
  import can never disagree about what is valid. Imported rows are stored as given (the "move to
  Applied" date rule is not applied), so export then import gives back the same applications.

## Follow-up flow

```mermaid
flowchart LR
  M[Move to Applied] -->|follow_up = applied + 7| DB[(applications)]
  E[Edit follow-up date] --> DB
  DB --> DF["due_followups(conn, today)"]
  DF --> P[Follow-ups page: Overdue, Due today]
  DF --> SB[Sidebar: N overdue]
  DF --> SC[Daily script file, issue 13]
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
