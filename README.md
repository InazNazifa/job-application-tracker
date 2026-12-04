# Job Application Tracker

Log job applications, never miss a follow-up, and check how a resume matches a posting with
evidence you can verify. Works fully offline. AI wording suggestions are optional and off by
default: they need your own Anthropic API key (model `claude-opus-5-5`).

**Demo:** <https://job-application-tracker-demo.streamlit.app> (made-up sample data only;
changes last for your browser session; the demo sleeps after 12 hours without visitors and the
first visit wakes it, which takes a little while; it never calls an AI service).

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
- **AI wording suggestions (optional, off by default):** with your own Anthropic key, in local
  mode, the Match page removes contact details, shows you the exact text, and sends it only
  after you tick a box. Each suggestion must quote a real line of your resume, is labelled "can
  be wrong", and is used only if you click Accept (it goes to a copy box; your resume is never
  changed). The hosted demo shows a saved example and never calls the AI service.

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

`data/private/` and `*.db` are git-ignored. The setting names are listed in `.env.example`.
`DEMO_MODE` and `JOBS_DB_PATH` come from the environment of the shell that starts the app (the
app does not load them from `.env`); `ANTHROPIC_API_KEY` may be in the environment or in `.env`
(git-ignored). See `docs/deployment.md` for all settings.

**Daily follow-up file (optional):** from the repository folder, with the venv's Python:

```
.venv\Scripts\python scripts\followups_daily.py      # Windows
.venv/bin/python scripts/followups_daily.py          # macOS / Linux
```

It writes today's overdue and due-today list to `output/followups-YYYY-MM-DD.txt` in the
repository (change the folder with `--output-dir DIR`, the database with `--db PATH`; default
`JOBS_DB_PATH`, else `data/private/jobs.db`). `docs/deployment.md` shows how to run it every
morning with Windows Task Scheduler.

**Optional AI:** `pip install -r requirements-ai.txt`, put your own key in `.env` as
`ANTHROPIC_API_KEY=...`, set a monthly spend limit at Anthropic, run in local mode and turn AI on
in Settings. Details in `docs/deployment.md`.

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
- AI suggestions can be wrong: the checks catch invented quotes, skills and numbers in digits,
  but not, for example, "ten years" written as words. Check every line before you accept it.
- The hosted demo sleeps after 12 hours without visitors; the first visit wakes it, which takes
  a little while.

Full list: `docs/limitations.md`.

## Data and privacy

**All sample data is made up**: one made-up person, made-up companies, made-up job texts and a
made-up resume (`data/sample/README.md`). Real use keeps everything on your own computer; the
tool makes no network calls unless you turn AI on, and then sends only the text you confirm.

## Documents

[Requirements](docs/requirements.md) · [Design](docs/design.md) ·
[Data dictionary](docs/data-dictionary.md) · [Methodology](docs/methodology.md) ·
[Controls](docs/controls.md) · [Testing](docs/testing.md) · [UAT](docs/uat.md) ·
[Deployment](docs/deployment.md) ·
[User guide](docs/user-guide.md) · [Limitations](docs/limitations.md) ·
[Maintenance](docs/maintenance.md) · [AI evaluation results](evals/results.md) ·
[Changelog](CHANGELOG.md)

## How it was built

Built with help from an AI coding assistant. Every part was reviewed and tested, and the author
can explain how each part works.

Licence: MIT.
