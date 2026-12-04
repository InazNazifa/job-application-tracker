# Deployment

## Settings

`DEMO_MODE` and `JOBS_DB_PATH` are read from the environment of the shell that starts the app;
the app does not load them from `.env`. `ANTHROPIC_API_KEY` may be in the environment or in
`.env` (git-ignored). The names are listed in `.env.example`. No setting is needed for the
demo.

| Name | Meaning | Default |
|---|---|---|
| `DEMO_MODE` | `1`/`true`/`yes`/`on`: demo mode (made-up sample in memory, nothing saved). `0`/`false`/`no`/`off`: local mode. | empty: demo mode unless `JOBS_DB_PATH` is set |
| `JOBS_DB_PATH` | Path of the SQLite file for local use. Setting it turns on local mode. | `data/private/jobs.db` (when local mode is forced with `DEMO_MODE=0`) |
| `ANTHROPIC_API_KEY` | Optional AI suggestions, your own key; leave empty to keep AI off. Read from the environment or from `.env` (the only setting the app reads from `.env` itself). Never shown, saved or logged. | empty |

For your own data, run locally with `JOBS_DB_PATH` set (or `DEMO_MODE=0`). The hosted demo is
deployed with no settings, so it always runs in demo mode.

## Run locally

From the repository folder, after the setup in the README, with the virtual environment active
(`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS / Linux):

```
streamlit run app.py
```

The app opens at http://localhost:8501. `DEMO_MODE` and `JOBS_DB_PATH` are read from the
environment of the shell that starts the app (the app does not load them from `.env`):

| Shell | Local mode with your own database |
|---|---|
| Windows PowerShell | `$env:JOBS_DB_PATH = "data/private/jobs.db"; streamlit run app.py` |
| Windows Command Prompt | `set JOBS_DB_PATH=data/private/jobs.db` then `streamlit run app.py` |
| macOS / Linux | `JOBS_DB_PATH=data/private/jobs.db streamlit run app.py` |

With no setting the app runs in demo mode (made-up sample, nothing saved).

## Optional AI suggestions (local mode only)

1. Install the optional package: `pip install -r requirements-ai.txt` (adds `anthropic` on top
   of `requirements.txt`; the app, the demo and the tests work without it).
2. Put your own key in `.env` as `ANTHROPIC_API_KEY=...` (or set it in the environment).
   `.env` is git-ignored; never commit it.
3. **Human step:** set a monthly spend limit for the key in the Anthropic console before using
   it. The app sends one request per Send click and has no spend limit of its own.
4. Run in local mode, turn on "Use AI wording suggestions" in Settings, then use the AI section
   on the Match page after a comparison. If the key is there but the package is not installed,
   Settings says so next to the switch.

The model is `claude-opus-5-5`, set in `src/jobs/ai.py` (`MODEL`). The hosted demo has no key and
never calls the provider; it shows a saved example. To check the prompt with your own key:
`python scripts/run_evals.py --live` (see `docs/maintenance.md`).

## Hosted demo

Streamlit Community Cloud, deployed from the GitHub repository with `app.py` as the entry point
and no secrets (no API key), so it always runs in demo mode and the AI section shows only the
saved example. Uploads are limited to 5 MB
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
