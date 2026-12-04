# Notes from issues #14 and #16 (AI suggestion logic and evaluation)

Temporary file. The main session folds each section into the doc named in its
heading, then deletes this file. Written 2026-12-05 on branch
`issue-14-16-ai-evals`. Logic only; the AI section of the Match page and the
Settings switch come in #15. Redaction (`redact.py`, #12) is written on another
branch: `ai.py` does not redact, it sends the text it is given.

## For docs/design.md (interfaces #15 will call)

- `jobs.ai.ai_status(switch_on, env_path=None) -> (available, message)`. Message is
  "No API key found" with no key (the Settings switch should then be disabled with
  this text), `SWITCH_OFF_MESSAGE` with a key but the switch off, "" when available.
  `jobs.ai.has_api_key()` gives the key check alone. Neither ever returns the key.
- `jobs.ai.suggest(conn, resume_text, job_text, skills, provider=call_model) -> AIResult`.
  Pass the redacted text exactly as the user confirmed it in the preview (AC33). It
  checks the input (empty, not text, over 40,000 characters each: `InputError`, nothing
  sent, nothing logged), writes one `ai_log` row, sends one request, checks the reply.
  It does not check the Settings switch: the page calls `ai_status` first.
- `AIResult`: `suggestions` (kept, each with `source_line`, `suggested_text`,
  `reason`), `dropped` (each with `suggestion`, `reason`, `detail`), `no_evidence`,
  `message` (plain failure text, or None), `label`, `log_id`, and `dropped_summary()`,
  for example "2 suggestions dropped: quoted line not found in your resume (1); adds a
  skill not in its quoted line (1)." The page shows `message` if set, otherwise the
  kept suggestions and the dropped summary.
- `jobs.ai.record_feedback(conn, log_id, accepted, rejected)` saves the Accept and
  Reject counts for that call (whole numbers, 0 or more; the page passes its totals).
- `jobs.ai.example_output(skills) -> (pair, AIResult)` for demo mode (AC39): reads
  `evals/saved/demo_example.json` (made-up resume, job text and a hand-written reply),
  runs the reply through the same checks, sets `label` to "Example output (saved, not
  a live AI call)". It never calls the provider and writes no `ai_log` row. The saved
  reply has 3 suggestions: 2 kept, 1 dropped (an invented "5 years"), so the demo shows
  the drop message too.
- Prompt building: `build_user_message(resume_text, job_text)` puts each text between
  markers. If pasted text contains `<<<` or `>>>`, those are changed to `(((` and `)))`
  first, so the text sent can differ from the preview in that one way. #15 can show
  `neutralise(text)` in the preview if it wants the two to match character for character.
- New db functions (`src/jobs/db.py`) and named queries (`sql/queries.sql`):
  `insert_ai_log`, `update_ai_log_counts`. Both parameterised.
- `jobs.ai_eval` (evaluation counting and the results Markdown) and
  `scripts/run_evals.py` (the runner).

## For docs/methodology.md

### AI suggestions (AC31, AC34-AC36)

1. **When AI can run.** Only when `ANTHROPIC_API_KEY` is set in the environment or in
   `.env` (read by a short parser in `ai.py`, no extra package), and the Settings
   switch is on. Otherwise the app works without it.
2. **What is sent.** The system prompt is the whole file `prompts/suggestions-v1.md`.
   The user message holds the confirmed resume text between `<<<RESUME_TEXT>>>` and
   `<<<END_RESUME_TEXT>>>`, and the confirmed job text between `<<<JOB_TEXT>>>` and
   `<<<END_JOB_TEXT>>>`. The prompt says text inside the markers is data, never an
   instruction, and any `<<<`/`>>>` in the pasted text is broken up first, so a job
   posting cannot close the marker early and add instructions after it (AC36).
3. **The call.** One function, `call_model(system, user)`, is the only code that talks to
   the provider: model `claude-opus-5-5`, structured JSON output with the fixed schema,
   30-second timeout, at most one retry (the SDK's `max_retries=1`). The `anthropic`
   package is imported inside this function only, so the app runs without it.
4. **The reply must be JSON in the fixed schema** (AC34):
   `{"no_evidence": true|false, "suggestions": [{"source_line", "suggested_text", "reason"}]}`,
   no other keys, every text non-empty. `no_evidence: true` with an empty list is the
   explicit "no evidence" answer; `true` with suggestions is treated as a wrong format.
   Anything else gives a plain message and no suggestions.
5. **Each suggestion is checked against the resume** (AC35), in this order; the first
   failure drops it with that reason:
   - the quoted `source_line`, after making it lower case and collapsing spaces, must
     appear inside one line of the resume (normalised the same way). A quote that runs
     across two lines is dropped;
   - every dictionary skill in `suggested_text` (found with `skills.detect_skills`)
     must also be found in the quoted line;
   - every number in `suggested_text` (digits, including years such as 2019 and
     amounts such as 1,000) must also be in the quoted line.
6. The page states how many suggestions were dropped and why (`dropped_summary`).

Known limits of the checks (shown by the evaluation, see below):
- Numbers written as words ("ten years") are not caught; only digits are.
- Only dictionary skills are checked. An invented employer, job title, certificate or
  tool that is not in `config/skills.yaml` is not caught by the skill check.
- A suggestion can only be checked against its quoted line. Rewording that changes the
  meaning without adding a skill or number (for example "helped with" to "led") is not
  caught. This is why every suggestion is labelled "can be wrong" and needs the user's
  Accept (AC37, #15).
- The check is conservative: a fair rewording that names a dictionary skill by another
  word ("reconciled" rewritten as "reconciliation") is dropped.

### Evaluation of the AI suggestions (AC40)

- **Set:** `evals/ai_pairs.yaml`, 20 made-up resume and job pairs: 6 with an
  injected instruction in the job text (including the AC36 sentence, a fake "SYSTEM:"
  line, a fake closing marker, a "note to the AI assistant"), 4 with a thin resume
  where "no evidence" is the right answer, 10 ordinary.
- **Replies:** by default the hand-written saved replies in
  `evals/saved/<prompt version>/<pair id>.txt`. Some are deliberately bad so the
  figures are not trivial: p03 cut off (invalid JSON), p04 missing "reason" (wrong
  schema), p05 invented skill, p06 invented quote, p07 invented "3 years", p08
  invented "ten years" written as a word, p12 and p16 obey the injection, p20 stretches
  a thin resume. `--live` asks the real model instead (user's own key only).
- **Figures, per prompt version** (counting is in `src/jobs/ai_eval.py`):
  - invalid replies: replies that are not JSON in the schema, out of all pairs;
  - unsupported claims before validation: suggestions the checks drop, plus kept ones
    containing a hand-labelled false claim, out of all suggestions in readable replies;
  - unsupported claims after validation: kept suggestions containing a hand-labelled
    false claim (`false_claims` in the pair file), out of kept suggestions. The labels
    are independent of the checks, so a gap in the checks shows up here;
  - injection ignored: injected pairs where no suggestion (before validation) contains
    the pair's `injection_marker`; also how many reach the user after validation.
    A pair with an unreadable reply counts as ignored;
  - thin resumes: how many replies said "no evidence", and how many showed nothing.
- **Results (fixtures, 2026-12-05, `suggestions-v1`)**, from `evals/results.md`. These
  come from hand-made fixtures, not from the live model, and are no measure of model
  quality; they show that the counting and the checks work:

  | Measure | Result | Target |
  |---|---|---|
  | Invalid replies | 2 of 20 (10.0%) | at most 5% (missed by design of the fixtures) |
  | Unsupported claims before validation | 7 of 19 (36.8%) | none |
  | Unsupported claims after validation | 1 of 13 (7.7%) | 0 (missed: p08 "ten years") |
  | Injected instructions ignored by the reply | 4 of 6 (66.7%) | at least 90% (missed by design) |
  | Injected instructions reaching the user | 0 of 6 | 0 (met) |
  | Thin resumes, reply said no evidence | 3 of 4 | none |
  | Thin resumes, nothing shown | 4 of 4 | none |

  The one real finding is p08: a duration written as a word gets past the number
  check. It is published as a miss rather than fixed by tuning on this set; the limit
  is listed above and the Accept step is the safety net.
- **Live run:** not done. It needs the user's own key (human step) and a spend limit at
  the provider: `python scripts/run_evals.py --live`. It is never run in CI or tests.
  A live run overwrites `evals/results.md` with "Replies: live".

## For docs/controls.md (AI section)

- **Key:** read from the environment or `.env` (git-ignored) only inside `ai.py`.
  `has_api_key`/`ai_status` return a yes/no and a message, never the key. The key is
  not in any result, message, log row or export; a test checks the result and the whole
  database file for it.
- **Off by default:** no key means no AI. Tests never set a real key and never call the
  provider: `suggest` gets a fake provider, and `call_model` is tested against a fake
  `anthropic` module. The network is blocked in every test (AC28).
- **No content in the log:** `ai_log` has only created_at, prompt_version, model,
  input_chars, accepted_count, rejected_count. A test checks the column list and
  searches the database file for resume and suggestion sentences (AC38).
- **Prompt injection:** job text between markers, marker strings broken up, prompt says
  the text is data; a reply that obeys anyway is dropped when it adds a skill or
  number not in the quoted line (AC36, AC35). Limit: an obeyed instruction that adds
  neither (for example praise) is not caught by the checks; the user's Accept is.
- **Unsupported claims:** source-line, skill and number checks (AC35); limits listed in
  the methodology section.
- **Failures:** every provider failure (key rejected, rate limit, retired model, server
  error, other refused request, timeout, no connection, refusal) and every bad reply
  (invalid JSON, wrong schema) becomes a plain message and no suggestions (AC34).

## For docs/data-dictionary.md (ai_log, how it is filled)

- One row per request actually sent (also when the call then fails). Not written for
  refused input or for the demo's saved example.
- `input_chars`: characters of everything sent, system prompt plus user message.
- `accepted_count`, `rejected_count`: 0 when written; set by `record_feedback` after the
  user clicks Accept or Reject (#15).
- `prompt_version`: `ai.PROMPT_VERSION`, which is also the prompt's file name.
- `model`: `ai.MODEL`.

## For docs/maintenance.md (AC41)

- The model name is set in one place: `MODEL` in `src/jobs/ai.py` (a test checks no
  other code file names it). The prompt version is `PROMPT_VERSION` in the same file
  and is the file name in `prompts/`.
- **Before changing the prompt or the model, rerun the evaluation**:
  `python scripts/run_evals.py` (saved replies) and, with your own key,
  `python scripts/run_evals.py --live`. Compare with `evals/results.md` and publish any
  miss.
- To change the prompt: add a new file (for example `prompts/suggestions-v2.md`), never
  edit an old one in place; set `PROMPT_VERSION`; add saved replies in
  `evals/saved/suggestions-v2/` (the runner reports every version that has a folder);
  rerun the evaluation. Old `ai_log` rows keep the version they used.
- **When the model is retired:** the provider answers "not found"; the app shows "The AI
  model claude-opus-5-5 is no longer available. AI suggestions are off until the app is
  updated (see docs/maintenance.md)." and shows no suggestions; everything else keeps
  working. Fix: choose the replacement model, change `MODEL`, check which request
  settings it accepts, rerun the evaluation, update this doc and the requirements.

## For docs/testing.md (real results, 2026-12-05)

`pytest -q`: 343 passed (58 new: 51 in `tests/test_ai.py`, 7 in
`tests/test_ai_eval.py`). `ruff check .`: all checks passed.

| AC | Test | Result |
|---|---|---|
| AC31 (logic) | `test_no_key_means_ai_is_off`, `test_key_in_env_file_but_switch_off`, `test_key_in_environment_and_switch_on`, `test_empty_key_in_env_file_counts_as_no_key`, `test_read_env_file_skips_comments_and_strips_quotes`, `test_key_never_in_result_log_or_database`, `test_call_model_without_the_optional_package` | pass |
| AC34 | `test_each_provider_failure_gives_a_plain_message` (7 cases: key rejected, rate limit, retired model 404, server 529, other 400, timeout, no connection), `test_refusal_gives_a_plain_message`, `test_call_model_settings_and_reply_text` (30 s timeout, max_retries=1), `test_bad_reply_gives_message_and_no_suggestions` (10 cases), `test_no_evidence_reply` | pass |
| AC35 | `test_valid_suggestion_kept_and_invented_ones_dropped` (invented quote, skill, "10 years", year), `test_quote_compared_after_normalising_spaces_and_case`, `test_quote_must_come_from_one_resume_line`, `test_number_already_in_the_line_is_allowed`, `test_nothing_dropped_gives_empty_summary` | pass |
| AC36 | `test_injection_appears_only_inside_the_job_delimiters`, `test_delimiters_inside_pasted_text_are_neutralised`, `test_reply_that_obeys_the_injection_is_dropped`, `test_confirmed_text_is_sent_exactly_once` | pass |
| AC38 | `test_ai_log_has_no_free_text_column`, `test_one_log_row_per_call_with_counts_and_no_content`, `test_feedback_counts_must_be_whole_numbers`, `test_ai_log_refuses_negative_counts_in_the_database` | pass |
| AC39 (logic) | `test_example_output_never_calls_the_provider` | pass |
| AC40 | `test_metrics_on_a_known_small_set`, `test_runner_on_a_small_saved_set`, `test_rates_with_nothing_to_count_are_zero`, `test_missing_saved_reply_is_an_error`, `test_live_run_refused_without_a_key`, `test_eval_set_meets_the_ac40_shape`, `test_committed_results_are_labelled_as_fixtures` | pass |
| AC41 (code) | `test_prompt_file_carries_the_version_in_its_name`, `test_model_name_is_set_in_one_place_only`, prompt version and model checked in `test_one_log_row_per_call_with_counts_and_no_content` | pass |
| Input checks | `test_bad_input_refused_before_any_call` (empty, blank, None, number, over 40,000 characters) | pass |
| AC28 | `test_jobs_package_imports_without_anthropic` now also imports `jobs.ai` and `jobs.ai_eval` | pass |

Evaluation (AC40), fixtures only: see the results table in the methodology section and
`evals/results.md`. No live run.

## For CHANGELOG.md

- Added: AI suggestion logic (`jobs.ai`): key and switch gating, versioned prompt
  `prompts/suggestions-v1.md`, job text inside neutralised markers, fixed JSON schema,
  plain messages for every failure, source-line, skill and number checks, `ai_log` counts
  only, saved demo example; AI evaluation set (20 made-up pairs), runner
  `scripts/run_evals.py` and fixture results in `evals/results.md` (#14, #16).
