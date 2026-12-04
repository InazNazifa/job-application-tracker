# Notes from issues #5 and #8 (match report and dashboard figures)

Temporary file. The main session folds each section into the doc named in its
heading, then deletes this file. Written 2026-12-05 on branch
`issue-5-8-match-dashboard`. Logic only; the Match and Dashboard pages come in #10.

## For docs/design.md (module interfaces the pages will call in #10)

- `jobs.resumes.save_resume(conn, version_name, text) -> int` saves text already
  checked by `jobs.documents`. Version name is stripped, required, at most 100
  characters, and unique (the `UNIQUE` constraint on `resumes.version_name` is the
  check; a duplicate raises `InputError` "A resume named '...' already exists. Choose
  another version name." and saves nothing). The check is case-sensitive, so "v1" and
  "V1" are two names. `list_resumes(conn)` (id, version_name, created_at, newest first,
  no text) and `get_resume(conn, resume_id)` (raises `InputError` if not found).
- `jobs.matching.compare(job_text, resume_text, skills) -> MatchReport` with
  `matched: [MatchedSkill(skill, resume_line, job_line)]`,
  `missing: [MissingSkill(skill, job_line)]`,
  `negated: [NegatedSkill(skill, resume_line)]` (resume skills "mentioned but negated"),
  `similarity: float | None` (0-1), `message: str | None`, and the property
  `overlap_label` ("Rough text overlap: NN%" or None). Matched and missing keep the
  order in which the job text asks for the skills. Empty job text or resume raises
  `InputError` with the AC17 message.
- `jobs.matching.run_match(conn, app_id, resume_id, skills) -> MatchReport` loads the
  application and resume, calls `compare`, and saves a `match_results` row. `resume_id`
  None (no saved resume) raises `InputError` "No resume saved yet. Add a resume first."
- Constants for the page: `OVERLAP_CAPTION`, `NO_JOB_SKILLS_MESSAGE`,
  `NO_RESUME_SKILLS_MESSAGE`, `NO_JOB_TEXT_MESSAGE`, `NO_RESUME_MESSAGE`,
  `METHOD_VERSION`. The page must show the matched/missing/negated evidence first, then
  `overlap_label` with `OVERLAP_CAPTION` under it, never colour-coded.
- `jobs.similarity.text_overlap(text_a, text_b) -> float` (0-1).
- `jobs.reports.build_dashboard(conn) -> Dashboard` with `message` ("No applications
  yet" or None), `funnel` (dict: Applied, Screening, Interview, Offer, Rejected,
  Withdrawn, No reply), `weekly` (DataFrame: week_start, applications), `total` (one
  rate row as a dict), `by_source` and `by_month` (DataFrames of rate rows),
  `median_days_to_reply` (float or None), `median_days_text` ("5.5" or "not enough
  data"). A rate row has group, applications, responses, response_rate ("2 of 5"),
  response_percent, interviews, interview_rate, interview_percent, note. A percent is
  missing when the group has under 10 applications: None in `total`, NaN in the
  DataFrames (pandas fills a gap in a number column), so the page should test it with
  `pd.isna`. `note` is "Too few applications for a percentage" or "".
- New db functions (`src/jobs/db.py`) and named queries (`sql/queries.sql`):
  `insert_resume`, `get_resume`, `list_resumes`, `insert_match_result`,
  `applications_for_report`, `all_history`. All parameterised.

## For docs/methodology.md

### Match report (AC15, AC17)

1. `detect_skills` (see the finding-skills section) runs once on the job text and once
   on the resume.
2. **Required skills** are the skills found in the job text and not negated there
   ("No SAS experience needed" does not make SAS required).
3. A required skill is **matched** when the resume has it (not negated); the report
   gives the resume line and the job line. Otherwise it is **missing**, with the job
   line that asked for it.
4. Skills the resume mentions only in negated form are listed separately as
   "mentioned but negated" with the resume line. All of them are listed, whether or
   not this job asks for them; if the job does ask for one, it is also in missing.
5. Edge cases: a job text with no dictionary skill gives "No skills from the dictionary
   were found in this job text", no overlap figure, and no saved result (there is no
   result to save). A resume with no dictionary skill gives every required skill as
   missing plus the note "No skills from the dictionary were found in this resume, so
   every required skill is shown as missing." An empty job text asks the user to add
   it; no saved resume asks the user to add one.
6. Each result is saved to `match_results` with the matched and missing skill names
   (JSON lists), the similarity (0-1) and `METHOD_VERSION` =
   `skills-dictionary+tfidf-v1`. Change the version whenever the skill rules, the
   dictionary format or the overlap method change, so old results can be told apart.

### Rough text overlap (AC16)

scikit-learn `TfidfVectorizer(stop_words="english")` is fitted on just the two texts
(resume and job text), and the figure is the cosine similarity of their two vectors,
shown as a whole percentage: "Rough text overlap: NN%". Because the vectorizer sees
only two texts, a word in both gets a lower weight than a word in one. Common English
words are dropped so "the" and "and" do not inflate it. Texts with no words left give
0. The value is clamped to 0-1 (rounding can give 1.0000000002 for identical texts).
It only says whether the two texts use the same words: it ignores meaning, synonyms
and order, and a resume can score high by repeating the posting. It is always shown
after the skill evidence, with the caption "This is not a hiring score and says
nothing about your chances." It is never on the dashboard or in exports as a score.

Measured (2026-12-05): identical texts 100%; the test job text against an unrelated
cooking sentence 0%; the test job text against the test resume 29%.

### Dashboard definitions (AC19-AC23)

From requirements US6 and Assumption 8, with these readings made precise:

- **Applied** (rate denominator): the application's history reaches Applied or a status
  that can only come after applying (Screening, Interview, Offer, Rejected, No reply).
  Saved is excluded; Saved -> Withdrawn never applied and is excluded.
- **Funnel, ever reached:** a stage counts as reached when the history holds that stage
  or a later one (Screening: Screening, Interview or Offer; Interview: Interview or
  Offer; Offer: Offer). So Applied -> Interview also counts as reaching Screening, and
  the funnel never gets wider further down. **Ended** counts use the current status
  (Rejected, Withdrawn, No reply); No reply can still change after a late reply.
- **Response:** the application ever reached Screening, Interview, Offer or Rejected.
  Withdrawn and No reply are not responses. This is the requirements' "move from
  Applied to Screening, Interview, Offer or Rejected", widened so that a late reply (No
  reply -> Screening) counts, and an application entered straight at Interview counts.
- **Interview rate:** the application ever reached Interview or Offer (an offer comes
  after, or instead of, an interview).
- **Days to reply:** the date of the first response minus applied_date, using real
  moves only. The first history row is written on the day the application is entered,
  so if it was entered straight at Interview that date is not a reply date and is
  skipped. Applications with no applied date are left out. The dashboard shows the
  median over all applied applications with a reply, or "not enough data" if none.
- **Applications per week:** by applied_date (any status with an applied date), weeks
  starting Monday, from the first to the last week with an application; weeks with none
  are 0.
- **By source / by month:** blank source is "Unknown"; month is the applied_date month
  (YYYY-MM), "Unknown" if blank. Groups with no applied application have no row.
- **Percentages:** a whole-number percentage is given only for a group of 10 or more
  applied applications (total, each source, each month). Smaller groups show counts
  only ("2 of 5") with the note "Too few applications for a percentage".
- **Empty register:** "No applications yet"; every figure is still present (zeros,
  empty tables, "0 of 0", "not enough data"), so nothing errors.

## For docs/data-dictionary.md

- `resumes.version_name`: stripped of outer spaces, 1-100 characters, unique
  (case-sensitive). `resumes.text`: the extracted or pasted text, unchanged.
- `match_results.matched` / `missing`: JSON lists of canonical skill names, in the
  order the job text asks for them. `similarity`: TF-IDF cosine 0-1 (shown as a
  percentage). `method_version`: `skills-dictionary+tfidf-v1`. A comparison with no
  required skill writes no row. Evidence lines are not stored; they are recomputed
  from the saved texts when the page is shown.

## For docs/testing.md (real results, 2026-12-05, Python 3.12.14, Windows 10)

`pytest -q`: 285 passed (39 new: 25 in `tests/test_matching.py`, 14 in
`tests/test_reports.py`). `ruff check .`: all checks passed.

| AC | Test(s) | Result |
|---|---|---|
| AC10 (save) | `test_resume_is_saved_and_listed`, `test_duplicate_version_name_is_refused_and_nothing_is_saved`, `test_bad_resume_input_is_refused` (6 cases) | pass |
| AC15 | `test_matched_and_missing_skills_come_with_their_lines`, `test_negated_resume_skill_is_shown_separately_and_not_matched`, `test_skills_are_listed_in_the_order_the_job_asks_for_them`, `test_result_is_saved_with_the_method_version`, `test_three_page_resume_against_2000_word_posting_is_under_5_seconds` | pass |
| AC16 (logic) | `test_identical_texts_give_100_percent`, `test_unrelated_texts_give_under_20_percent`, `test_texts_with_only_common_words_give_0`, `test_caption_is_the_fixed_text`, `test_overlap_label_shows_a_whole_percentage` | pass; caption on the page is tested in #10 |
| AC17 (logic) | `test_job_text_with_no_dictionary_skill_gives_a_message_and_no_percentage`, `test_resume_with_no_dictionary_skill_shows_every_required_skill_as_missing`, `test_application_with_no_job_text_asks_for_it` (2), `test_no_saved_resume_asks_for_one`, `test_text_of_the_wrong_type_gives_a_message` (2) | pass |
| AC19 | `test_funnel_counts_ever_reached_and_ended` (hand-counted scenario), `test_funnel_and_rates_equal_a_plain_sql_recount` (30 applications, plain SQL recount) | pass; recount on `data/sample/` to be added once #7 is merged |
| AC20 (logic) | `test_applications_per_week_start_monday_and_fill_empty_weeks`, `test_one_applied_application` | pass |
| AC21 (logic) | `test_total_rates_and_median_days_to_reply`, `test_rates_by_source_with_blank_source_as_unknown`, `test_rates_by_month_of_applied_date`, `test_funnel_and_rates_equal_a_plain_sql_recount` | pass |
| AC22 | `test_total_of_9_shows_counts_only_with_the_note`, `test_total_of_10_shows_a_percentage`, `test_rule_applies_to_each_source` (9 and 10 in one source) | pass |
| AC23 (logic) | `test_zero_applications_give_the_message_and_no_errors`, `test_one_saved_application_with_no_history_change`, `test_one_applied_application`, `test_all_applications_in_one_source` | pass |

Expected dashboard values are hand-counted from the scenario written in the test or
recounted with plain SQL against `status_history` and `applications`, never with
`jobs.reports`. Two deliberate breaks were tried and caught: counting No reply as a
response (5 tests failed) and lowering the percentage threshold to 9 (2 tests failed).

**Timing (AC15, NFR1, target under 5 s):** `run_match` on a 150-line resume (about 3
pages) against a 2,200-word posting, including detection on both texts, TF-IDF and
saving the result: 0.207 s, 0.215 s, 0.222 s over three runs on the dev machine. The
test asserts under 5 s. Not included: loading `config/skills.yaml` (once, then reused)
and importing scikit-learn, which `jobs.similarity` does when it is first imported:
7.48 s and 7.44 s in two fresh processes on the dev machine. That cost is paid once per
app start, not per comparison, so the app should import `jobs.matching` at start-up
(not inside the Match button handler) or the first comparison after a start takes over
5 s.

## For CHANGELOG.md (Unreleased, Added)

- Resume save with a unique version name; match report with matched, missing and
  "mentioned but negated" skills and their source lines, rough text overlap (TF-IDF)
  with the fixed caption, edge-case messages, and results saved with the method
  version (#5, AC10, AC15-AC17).
- Dashboard figures: funnel from status history, applications per week with empty
  weeks, response and interview rates by source and by month with counts, median days
  to reply, and percentages only for groups of 10 or more (#8, AC19-AC23).
