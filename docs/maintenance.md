# Maintenance

Run every command from the repo root with the virtual environment active. After any change,
run `python -m pytest -q` and `ruff check .` before committing.

## AI prompt and model (AC41)

- The model name is set in one place: `MODEL` in `src/jobs/ai.py` (a test checks that no other
  code file names it). The prompt version is `PROMPT_VERSION` in the same file and is the file
  name in `prompts/`. Both are saved in every `ai_log` row.
- **Before changing the prompt or the model, rerun the evaluation**:
  `python scripts/run_evals.py` (saved replies, no key, no network) and, with your own key and
  a spend limit set, `python scripts/run_evals.py --live`. Compare with `evals/results.md` and
  publish any miss with its failing cases (`docs/methodology.md`, "Evaluation of the AI
  suggestions").
- **To change the prompt:** add a new file (for example `prompts/suggestions-v2.md`); never edit
  an old one in place. Set `PROMPT_VERSION`, add saved replies in `evals/saved/suggestions-v2/`
  (the runner reports every version that has a folder), rerun the evaluation. Old `ai_log` rows
  keep the version they used.
- **When the model is retired:** the provider answers "not found", and the Match page shows
  "The AI model claude-opus-5-5 is no longer available. AI suggestions are off until the app is
  updated (see docs/maintenance.md)." with no suggestions; everything else keeps working. Fix:
  choose the replacement model, change `MODEL`, check which request settings it accepts (in
  `call_model`), rerun the evaluation, then update this doc, `docs/requirements.md`, the README
  and `docs/deployment.md`.

## Routine tasks

### Add or change a skill

Edit `config/skills.yaml` only (no code change). Then run `python scripts/evaluate_skills.py`
and copy the new precision and recall, with the date, into `docs/methodology.md` and
`docs/testing.md`. Tune on the dev split only, never on the hold-out (`docs/methodology.md`).
The AI skill check uses the same dictionary, so a new skill is also checked in AI suggestions.

### Update the sample data

The files are in `data/sample/` (all made up, see its README). Dates are written as if today
were 2026-12-05. After a change, run the tests: `tests/test_demo.py` checks the sample loads,
that companies use the made-up words and that every email and link is on `example.com`.

### Upgrade a package

Change the pinned version in `requirements.txt` (or `requirements-ai.txt` for `anthropic`), run
the tests and ruff, and for `anthropic` also check that `call_model` still maps each error class
to its message (`tests/test_ai.py` uses a fake module, so read the SDK's changelog too).

### Back up your own data

Local mode keeps everything in one SQLite file (`JOBS_DB_PATH`, default
`data/private/jobs.db`). Copy that file while the app is stopped, or use Settings > Export.

## Common faults

| What you see | Cause | Fix |
|---|---|---|
| Settings: switch disabled, "No API key found" | No `ANTHROPIC_API_KEY` in the environment or `.env`, or the app is in demo mode | Add the key to `.env`, run in local mode (`JOBS_DB_PATH` set) |
| "The optional AI package is not installed..." (on Settings, next to the switch, as soon as a key is found) | `anthropic` missing | `pip install -r requirements-ai.txt` |
| "The API key was rejected. Check ANTHROPIC_API_KEY in your environment or .env file." | Wrong or revoked key | Replace the key where it is set (the environment wins over `.env`) and restart the app |
| "The AI service is busy (rate limit)..." or "...is down at the moment" | Provider limit or outage | Wait and try again; the rest of the app works |
| "The AI model ... is no longer available..." | Model retired | See "When the model is retired" above |
| "The text contains <<< or >>>..." | Those strings were typed into the preview | Remove them and send again |
| Match page: a message naming `config/skills.yaml` | The skills file has a YAML or format error | Fix what the message describes; the app reads the file again on the next Compare |
| "No text found, this may be a scanned image" | Scanned PDF | Paste the resume text instead |
| App starts in demo mode with your data missing | `JOBS_DB_PATH` not set in the shell that started the app | Set it before `streamlit run app.py` (`docs/deployment.md`) |
| Daily follow-up script: exit code 1 | Database file not found at `--db`, `JOBS_DB_PATH` or the default | Pass the right path with `--db` |

## Handover notes

- Screens are in `app.py` only; every rule, check and figure is in `src/jobs/` and unit-tested
  without Streamlit. SQL is only in `sql/`. Start with `docs/design.md`.
- AI is optional and isolated: `src/jobs/ai.py` (logic; `call_model` is the only code that
  talks to the provider), `src/jobs/redact.py` (redaction), `prompts/`, `evals/`. The app and
  every test run without `anthropic` installed and with the network blocked.
- Tests never call a real provider and never use a real key. Keep it that way: replace
  `ai.call_model` (or pass `provider=`) in any new AI test.
- Never commit `.env`, a database file or anything in `data/private/` or `output/`.
- Measured figures (skill detection, timing, AI evaluation) are in `docs/testing.md` and
  `docs/methodology.md`, with their misses published. Rerun and update them when the logic
  they measure changes.
