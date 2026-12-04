# Job Application Tracker

Log job applications, never miss a follow-up, and check how a resume matches a posting with
evidence you can verify. Works fully offline; AI suggestions are optional, not built in this
version, and off.

**Problem.** Job seekers lose track of applications, forget to follow up, and cannot tell how
well a resume fits a posting. This tool keeps one register with a dated status history, lists
what is due for follow-up, compares a resume with a posting line by line, and shows which
sources get replies.

## Features

- **Applications:** add in under a minute (company, role, source, status), or with every
  detail; filter by status or source and search; edit; move the status through allowed steps
  only, with a full history.
- **Follow-ups:** overdue (with days) and due today; mark done or postpone 1-30 days. The
  overdue count is in the sidebar on every page.
- **Match:** add a resume (PDF, DOCX or pasted text) and compare it with a posting: matched
  skills with the resume line and the job line, missing skills with the job line, and skills
  your resume mentions only as "no experience in ...". A rough text overlap comes last and is
  clearly **not a hiring score**.
- **Dashboard:** funnel, applications per week, response and interview rates by source and
  month (counts always, percentages only for groups of 10 or more), median days to reply.
- **Settings:** export to CSV (applications and status history), import from CSV with a
  template and a report of every rejected row, delete all data with a typed confirmation.
- **Daily follow-up file:** an optional script writes today's list to a text file.

## Quick start

Needs Python 3.12.

**Windows (PowerShell)**

```
git clone <repository URL>
cd job-application-tracker
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\streamlit run app.py
```

**macOS / Linux**

```
git clone <repository URL>
cd job-application-tracker
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

The app opens at http://localhost:8501.

## Demo mode and local mode

- **Demo mode** (the default when nothing is set): loads made-up sample data into memory for
  your browser session. Nothing is saved; a restart brings the sample back. The hosted demo
  always runs this way. Use sample files only there, since it is a public server.
- **Local mode** (for your own data): set `JOBS_DB_PATH` before starting, and everything is
  saved in that SQLite file on your computer.

```
$env:JOBS_DB_PATH = "data/private/jobs.db"; .venv\Scripts\streamlit run app.py   # PowerShell
JOBS_DB_PATH=data/private/jobs.db .venv/bin/streamlit run app.py              # macOS / Linux
```

`data/private/` and `*.db` are git-ignored. The setting names are listed in `.env.example`;
the app reads them from the environment (it does not load `.env` by itself). See
`docs/deployment.md` for all settings and the optional daily follow-up job.

## Tests

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check .
```

Every test runs with the network blocked. Latest results are in `docs/testing.md`.

## Limitations

- The match uses a fixed dictionary of skill words; anything not in it is not seen. It is not a
  hiring score.
- Negation is recognised for a short list of phrases only; PDF columns can be read in the wrong
  order; scanned PDFs must be pasted as text.
- AI wording suggestions are not built in this version.
- The hosted demo sleeps after 12 hours without visitors; the first visit wakes it, which takes
  a little while.

Full list: `docs/limitations.md`.

## Data and privacy

**All sample data is made up**: one made-up person, made-up companies, made-up job texts and a
made-up resume (`data/sample/README.md`). Real use keeps everything on your own computer; the
tool makes no network calls.

## Documents

[Requirements](docs/requirements.md) · [Design](docs/design.md) ·
[Data dictionary](docs/data-dictionary.md) · [Methodology](docs/methodology.md) ·
[Controls](docs/controls.md) · [Testing](docs/testing.md) · [Deployment](docs/deployment.md) ·
[User guide](docs/user-guide.md) · [Limitations](docs/limitations.md) ·
[Changelog](CHANGELOG.md)

## How it was built

Built with help from an AI coding assistant. Every part was reviewed and tested, and the author
can explain how each part works.

Licence: MIT.
