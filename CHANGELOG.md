# Changelog

## [Unreleased]

- Repository scaffold, CI.
- Application register (add, edit, list, filter, search) with input checks, allowed status
  moves, status history and applied/follow-up date rules; follow-ups (overdue and due today,
  mark done, postpone, overdue count); full database schema; network-blocked test suite.
- CSV export of applications and status history with formula escaping; CSV import with a
  template, per-row reasons, duplicate skipping and file checks; delete all data with typed
  DELETE confirmation.
- Demo mode (made-up sample of 18 applications, histories and a resume, loaded per session
  in memory with dates moved to today) and local mode (SQLite file at JOBS_DB_PATH).
- Redaction of emails, phone numbers, addresses, IC and passport-like numbers and links
  before any AI request, with counts per kind (names and employers are a stated limit).
- Resume reading from PDF, DOCX or pasted text with size, type, magic-byte, password, damage
  and scanned-PDF checks (#3, AC10, AC11).
- Skill dictionary of 95 skills with synonyms in `config/skills.yaml`, whole-word matching with
  short-name and negation rules, source line per skill, and a labelled evaluation set with
  `scripts/evaluate_skills.py` (hold-out precision 95.4%, recall 98.4%) (#4, AC12-AC14, AC18).
- Resume save with a unique version name; match report with matched, missing and "mentioned
  but negated" skills and their source lines, rough text overlap (TF-IDF) with the fixed
  caption, edge-case messages, and results saved with the method version (#5, AC10, AC15-AC17).
- Dashboard figures: funnel from status history, applications per week with empty weeks,
  response and interview rates by source and by month with counts, median days to reply, and
  percentages only for groups of 10 or more (#8, AC19-AC23).
- Streamlit app (`app.py`) with five pages: Applications (quick-path add form, filters and
  search, status change offering only allowed moves, edit, history newest first), Follow-ups
  (overdue and due today, mark done, postpone 1-30 days), Match (add a resume by upload or
  paste, evidence tables, then the rough overlap with its caption), Dashboard (funnel and weekly
  bar charts with values on the bars, rate tables with counts) and Settings (AI shown as Off,
  data notice and limitations, CSV export, import with per-row report, delete all). Overdue
  count in the sidebar on every page; demo notice on upload pages (#9, #10).
- Daily follow-up file `scripts/followups_daily.py` writing `output/followups-YYYY-MM-DD.txt`,
  with Task Scheduler create and delete commands in `docs/deployment.md` (#13, AC42, AC43).
- Docs: `docs/limitations.md` and `docs/user-guide.md`; methodology, design, controls, data
  dictionary and testing updated with the matching, dashboard and screen work.
- AI suggestion logic (`jobs.ai`): key and switch gating, versioned prompt
  `prompts/suggestions-v1.md`, job text inside neutralised markers, fixed JSON schema, plain
  messages for every failure, source-line, skill and number checks, `ai_log` counts only, saved
  demo example; AI evaluation set (20 made-up pairs), runner `scripts/run_evals.py` and fixture
  results in `evals/results.md` (#14, #16).
- AI screens (#15, AC31, AC33, AC37, AC39): Settings switch (off by default, enabled only in
  local mode with a key, otherwise "No API key found"); on the Match page after a comparison,
  the saved example in demo mode, or a three-step live flow (redaction counts, the exact text
  in editable boxes, a confirmation tick before Send, Cancel sends nothing), then labelled
  suggestions with Accept and Reject, a copy box and the dropped count and reasons.
  `ai.suggest` now looks up `call_model` at call time, so tests can replace it for the whole
  app. New `docs/maintenance.md`; AI sections in methodology, controls, design, data
  dictionary, deployment, user guide, limitations and testing.
- Fixes from the AI pre-UAT dry run (#11): the empty-register message matches each mode (local:
  add one or import a CSV; demo: reload for the sample), an oversize CSV shows its real size
  rounded up ("5.01 MB", never "5.00 MB"), a semicolon-separated CSV gets its own message, the
  delete message says "Type exactly DELETE (capital letters, no spaces)", the import section
  shows the date rule and why Import is disabled, and the README gives the daily-script command.
- Fixes from the AI-screen dry run (US5): the docs agree on where settings come from
  (`DEMO_MODE`/`JOBS_DB_PATH` from the shell, `ANTHROPIC_API_KEY` from the environment or
  `.env`); with no key the Match page says how to turn AI on; dropped suggestions are listed
  with what was not found (never offered for Accept); "All suggestions were dropped by the
  checks, so none is shown."; the key-rejected message names `ANTHROPIC_API_KEY` and both
  places; Settings warns when a key is found but the `anthropic` package is missing; the
  40,000-character limit is shown before Send and the refusal gives the actual count.
