# Design

## Modules (so far)

```mermaid
flowchart LR
  UI[app.py screens, issue 9] --> A[applications.py<br/>checks, add, edit, list, status change]
  UI --> F[followups.py<br/>due_followups, mark done, postpone]
  UI --> C[csv_io.py<br/>export, import, delete all]
  C -->|clean_form| A
  C --> D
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
