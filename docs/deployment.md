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
