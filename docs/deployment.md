# Deployment

## Settings

Settings are read from the environment (locally from `.env`, which is git-ignored; names are
listed in `.env.example`). No setting is needed for the demo.

| Name | Meaning | Default |
|---|---|---|
| `DEMO_MODE` | `1`/`true`/`yes`/`on`: demo mode (made-up sample in memory, nothing saved). `0`/`false`/`no`/`off`: local mode. | empty: demo mode unless `JOBS_DB_PATH` is set |
| `JOBS_DB_PATH` | Path of the SQLite file for local use. Setting it turns on local mode. | `data/private/jobs.db` (when local mode is forced with `DEMO_MODE=0`) |
| `ANTHROPIC_API_KEY` | Optional AI suggestions; leave empty to keep AI off. | empty |

For your own data, run locally with `JOBS_DB_PATH` set (or `DEMO_MODE=0`). The hosted demo is
deployed with no settings, so it always runs in demo mode.

## Run locally

From the repository folder, after the setup in the README, with the virtual environment active
(`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS / Linux):

```
streamlit run app.py
```

The app opens at http://localhost:8501. Settings are read from the environment of the shell that
starts the app (the app does not load `.env` by itself):

| Shell | Local mode with your own database |
|---|---|
| Windows PowerShell | `$env:JOBS_DB_PATH = "data/private/jobs.db"; streamlit run app.py` |
| Windows Command Prompt | `set JOBS_DB_PATH=data/private/jobs.db` then `streamlit run app.py` |
| macOS / Linux | `JOBS_DB_PATH=data/private/jobs.db streamlit run app.py` |

With no setting the app runs in demo mode (made-up sample, nothing saved).

## Hosted demo

Streamlit Community Cloud, deployed from the GitHub repository with `app.py` as the entry point
and no secrets, so it always runs in demo mode. Uploads are limited to 5 MB
(`.streamlit/config.toml`). The demo sleeps after 12 hours without visitors. Rollback: redeploy
an earlier commit or release tag.

## Daily follow-up file (optional)

`scripts/followups_daily.py` writes `output/followups-YYYY-MM-DD.txt` with the overdue and
due-today follow-ups (same list as the Follow-ups page). Run it by hand:

```
.venv\Scripts\python scripts\followups_daily.py
```

It reads `--db PATH` if given, else `JOBS_DB_PATH`, else `data/private/jobs.db` inside the
repository. A missing database gives an error message and exit code 1. Running it twice on one
day replaces that day's file.

**Run it every morning with Windows Task Scheduler (optional, on your own computer only).**
Replace `C:\path\to\job-application-tracker` with the folder where you cloned the repository.
Task Scheduler does not see variables set in your shell, so pass the database with `--db` if it
is not the default `data\private\jobs.db`.

Create a daily job at 08:00 named `AZ-job-application-tracker-followups`:

```
schtasks /Create /TN "AZ-job-application-tracker-followups" /SC DAILY /ST 08:00 /TR "\"C:\path\to\job-application-tracker\.venv\Scripts\python.exe\" \"C:\path\to\job-application-tracker\scripts\followups_daily.py\""
```

Check it, or run it once now:

```
schtasks /Query /TN "AZ-job-application-tracker-followups"
schtasks /Run /TN "AZ-job-application-tracker-followups"
```

Remove it:

```
schtasks /Delete /TN "AZ-job-application-tracker-followups" /F
```

The job runs only while you are logged in (the default for `schtasks /Create` without `/RU`).
