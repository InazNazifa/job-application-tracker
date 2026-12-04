# Testing

## How to run

```
.venv/Scripts/python -m pytest -q     # Windows; on Linux/macOS: .venv/bin/python -m pytest -q
.venv/Scripts/ruff check .
```

Tests use an in-memory SQLite database (`db.connect(":memory:")`), or a temporary file when a
test checks that data survives a reload. Every test runs with the network blocked
(`tests/conftest.py`). Dates are fixed (today = 2026-12-05), never the system clock. CI runs both
commands on every push to `main` and on every pull request (`.github/workflows/ci.yml`).

## Latest results

Run 2026-12-05 on branch `issue-11-17-uat-fixes-docs` (from `main` at `b75faea`), Windows 10,
Python 3.12.14, pytest 9.2.0, ruff 0.17.6, `anthropic` not installed.

```
python -m pytest -q    495 passed in 32.94s
ruff check .           All checks passed!
```

| File | Tests |
|---|---|
| `test_status.py` | 71 |
| `test_skills.py` | 65 |
| `test_ai.py` | 54 |
| `test_redact.py` | 51 |
| `test_applications.py` | 43 |
| `test_csv_io.py` | 34 |
| `test_followups.py` | 28 |
| `test_documents.py` | 27 |
| `test_matching.py` | 25 |
| `test_demo.py` | 24 |
| `test_app.py` (screens, Streamlit AppTest) | 22 |
| `test_reports.py` | 15 |
| `test_app_ai.py` (AI screens, Streamlit AppTest) | 10 |
| `test_db.py` | 7 |
| `test_ai_eval.py` | 7 |
| `test_followups_daily.py` | 6 |
| `test_no_network.py` | 4 |
| `test_smoke.py` | 1 |

`test_app.py` runs `app.py` in demo mode with Streamlit's `AppTest` (no browser), plus one
local-mode run on an empty temporary database. The first run
in a process imports scikit-learn, so its timeout is 90 s. `test_app_ai.py` runs it in demo mode
and in local mode on a temporary database with a made-up key and `ai.call_model` replaced by a
fake that records each call (or fails the test if called, in demo mode). The 32 screen tests
take about 25 s in total on the dev machine.

**AI evaluation (AC40), `python scripts/run_evals.py`, saved fixtures, not the live model:**
`suggestions-v1`, 20 pairs: invalid replies 2 of 20 (target at most 5%, missed by design of the
fixtures); unsupported claims after validation 1 of 13 (target 0, missed: p08 "ten years"
written as a word); injected instructions ignored by the reply 4 of 6 (target 90%, missed by
design), reaching the user 0 of 6 (met). Full table and failing cases in `evals/results.md` and
`docs/methodology.md`. No live run (needs the user's own key).

**Skill detection (AC18), `python scripts/evaluate_skills.py`:** dev precision 100.0%, recall
100.0%; hold-out precision 95.4%, recall 98.4% (targets 95% and 90%, met). Every miss is listed
in `docs/methodology.md`.

**Timing (AC15, NFR1, target under 5 s):** `run_match` on a 150-line resume (about 3 pages)
against a 2,200-word posting, including detection on both texts, TF-IDF and saving the result:
0.207 s, 0.215 s, 0.222 s over three runs on the dev machine; the test asserts under 5 s.
`detect_skills` alone on a 150-line resume plus a 2,500-word job text: 0.17 s. Not included:
importing scikit-learn (7.48 s and 7.44 s in two fresh processes), which the app pays once at
start-up because `app.py` imports `jobs.matching` at the top, not in the Compare button.

**Deliberate breaks** (each caught, then undone): counting No reply as a response (5 dashboard
tests failed); lowering the percentage threshold to 9 (2 tests failed); sending the unedited
preview text instead of the text in the boxes on the Match page (1 AI screen test failed).

Test fixtures for documents are made-up files built inside the test files (a hand-written text
PDF, a PDF with no text layer, a PDF whose encryption entry fails the empty-password check,
python-docx documents, a fake `MZ` executable, an OLE header for a password-protected DOCX,
truncated and garbage files). No binary fixtures are committed. Dashboard expected values are
counted by hand from the scenario in the test, recounted with plain SQL, or recounted from the
`data/sample/` files, never with `jobs.reports`.

**UAT:** `docs/uat.md`. The real UAT with a person has not been run yet. The two AI persona
dry runs recorded there are not UAT and not a sign-off.

## Acceptance criteria to tests

All 43 ACs (AC1-AC43) are mapped below to a test or, for AC29, to the document that shows it.

| AC | What is checked | Tests |
|---|---|---|
| AC1 | Full record and quick-path record read back unchanged; empty company or role refused, nothing saved | `test_applications.py`: `test_full_record_reads_back_unchanged`, `test_quick_path_needs_only_company_role_source_and_status`, `test_missing_company_or_role_is_refused_and_nothing_saved` |
| AC1 (screen) | Quick path through the Add form saves; an empty company shows "Company is required." and saves nothing | `test_app.py`: `test_quick_path_add_*`, `test_add_without_company_names_the_field_and_saves_nothing` |
| AC2 | Bad link, 20,001-character job text, invalid or future date, unknown source, wrong type: plain message, nothing saved; limits inclusive; `DD/MM/YYYY` accepted; `<script>` and SQL-injection text stored exactly | `test_applications.py`: `test_bad_input_gives_a_plain_message_and_saves_nothing` (11 cases), `test_limits_are_inclusive`, `test_dates_accept_iso_day_first_and_date_objects`, `test_risky_text_is_stored_exactly_as_typed` |
| AC2 (display) | `<script>alert(1)</script>` as company and `x'); DROP TABLE applications;--` as role saved through the Add form, shown in the table exactly as typed, no error | `test_app.py`: `test_quick_path_add_stores_risky_text_exactly_and_shows_it_as_plain_text` |
| AC3 (logic) | List with table columns; filter by status, source, both; case-insensitive search of company or role; wildcards are plain text; empty message per mode (local: add or import a CSV; demo: reload for the sample) and no-match message; edit notes, follow-up date, location | `test_applications.py`: `test_list_*`, `test_filter_by_status_and_source`, `test_search_*`, `test_empty_database_and_no_match_messages`, `test_edit_*` |
| AC3 (screen) | Add form, filters by source and search, "No applications match"; the demo's empty message after delete-all; local mode on an empty file shows "No applications yet. Add one above or import a CSV on Settings." | `test_app.py`: `test_quick_path_add_stores_risky_text_exactly_and_shows_it_as_plain_text`, `test_filters_and_search`, `test_delete_needs_the_exact_word`, `test_local_mode_empty_register_points_to_add_and_import` |
| AC4 | Exactly 8 statuses; moves match Assumption 6; all 22 allowed moves succeed; all 42 other moves refused with no change to application or history; message lists allowed next statuses | `test_status.py` (all) |
| AC5 | First history row from nothing; 4 changes give 5 rows newest first; refused move adds no row | `test_applications.py`: `test_history_has_a_row_per_change_newest_first`, `test_first_history_row_is_from_nothing_to_the_starting_status` |
| AC4, AC5 (screen) | A Saved application offers only Applied and Withdrawn; the move adds a history row shown newest first | `test_app.py`: `test_status_change_offers_allowed_moves_and_adds_history` |
| AC6 | Move to Applied sets blank applied date to today and follow-up +7; keeps existing applied date; Offer/Rejected/Withdrawn clear follow-up; follow-up editable to on or after applied date | `test_applications.py`: `test_moving_to_applied_*`, `test_adding_as_applied_*`, `test_closing_statuses_clear_the_follow_up_date`, `test_follow_up_can_be_edited_to_the_applied_date_but_not_before` |
| AC7 | Day before / same day / day after; only Applied, Screening, Interview listed; overdue and due-today split, oldest first, days overdue | `test_followups.py`: `test_day_before_same_day_and_day_after`, `test_followed_up_statuses_are_listed`, `test_other_statuses_are_never_listed`, `test_split_and_oldest_first` |
| AC8 | Mark done clears date and adds note, persists after reopening the file; postpone 1-30 days from today persists; 0, negative, 31, text, empty, decimal, boolean refused | `test_followups.py`: `test_mark_done_*`, `test_postpone_moves_the_date_from_today_and_survives_reload`, `test_bad_postpone_is_refused_and_changes_nothing` |
| AC8 (screen) | Mark done and Postpone buttons change the data and the list | `test_app.py`: `test_mark_done_lowers_the_sidebar_count`, `test_postpone_moves_the_follow_up_date` |
| AC9 (logic) | Overdue count and "0 overdue" label; due-today not counted | `test_followups.py`: `test_sidebar_label_shows_zero_overdue`, `test_split_and_oldest_first` |
| AC9 (screen) | Sidebar shows "4 overdue" on all five pages of the demo; "3 overdue" after Mark done or Postpone; "0 overdue" after delete-all | `test_app.py`: `test_every_page_renders_in_demo_mode_with_the_overdue_count` (5 pages), `test_mark_done_lowers_the_sidebar_count`, `test_postpone_moves_the_follow_up_date`, `test_delete_needs_the_exact_word` |
| AC10 | One sample of each type extracts a known sentence (text PDF, DOCX including tables, pasted text); resume saved and listed; duplicate version name refused, nothing saved; bad name or text refused (6 cases) | `test_documents.py`: `test_pdf_text_is_extracted`, `test_docx_text_is_extracted_including_tables`, `test_pasted_text_is_returned_stripped`; `test_matching.py`: `test_resume_is_saved_and_listed`, `test_duplicate_version_name_is_refused_and_nothing_is_saved`, `test_bad_resume_input_is_refused`; `test_app.py`: `test_docx_resume_upload_is_saved` (screen: a DOCX uploaded on the Match page is saved and offered) |
| AC11 | Empty file; over 5 MB refused before parsing, exactly 5 MB passes; 5 other extensions; renamed executable; PDF renamed `.docx`; corrupt and truncated PDF; corrupt DOCX; zip that is not Word; password-protected PDF and DOCX; scanned PDF gives the exact message; DOCX with no text; non-bytes upload; empty, short (under 50), very long and non-string pasted text. Screen: a short pasted resume shows the message | `test_documents.py` (27 tests); `test_app.py`: `test_short_pasted_resume_is_refused` |
| AC12 | Shipped dictionary has 95 skills (at least 60) covering the required groups; synonyms resolve (4 + finance); a skill added by YAML edit only; 13 bad-file cases and a missing file each give a message naming the file | `test_skills.py`: `test_shipped_dictionary_*`, `test_synonyms_resolve_to_the_canonical_name`, `test_finance_synonyms_resolve`, `test_adding_a_skill_needs_only_a_yaml_edit`, `test_bad_skills_file_gives_a_message_naming_the_file`, `test_missing_skills_file_gives_a_message_naming_the_file` |
| AC13 | 22 pass/fail cases for R, Go, C, C++, C#, SQL, Excel, AI; longest overlapping match wins; each skill has its source line; a very long line gives its sentence | `test_skills.py`: `test_whole_word_and_case_rules`, `test_longest_overlapping_match_wins`, `test_each_skill_comes_with_its_source_line`, `test_a_very_long_line_gives_its_sentence_as_the_source` |
| AC14 | 11 negation cases (8 resume, 3 job text, all six patterns); negation stops at a new clause and at the sentence end; a skill used positively elsewhere counts as found | `test_skills.py`: `test_negated_skills_are_not_counted`, `test_negation_stops_at_a_new_clause`, `test_negation_does_not_reach_the_next_sentence`, `test_skill_used_positively_elsewhere_counts_as_found` |
| AC15 | Matched and missing skills with their lines; negated resume skill shown separately; job order kept; result saved with the method version; 3-page resume against a 2,000-word posting under 5 s. Screen: Compare on demo application 1 shows the matched and missing tables and saves one `match_results` row | `test_matching.py`: `test_matched_and_missing_skills_come_with_their_lines`, `test_negated_resume_skill_is_shown_separately_and_not_matched`, `test_skills_are_listed_in_the_order_the_job_asks_for_them`, `test_result_is_saved_with_the_method_version`, `test_three_page_resume_against_2000_word_posting_is_under_5_seconds`; `test_app.py`: `test_match_shows_evidence_then_overlap_with_the_caption` |
| AC16 | Identical texts 100%; unrelated texts under 20%; only common words 0; fixed caption text; whole-percentage label. Screen: "Rough text overlap: NN%" and the caption appear after a comparison | `test_matching.py`: `test_identical_texts_give_100_percent`, `test_unrelated_texts_give_under_20_percent`, `test_texts_with_only_common_words_give_0`, `test_caption_is_the_fixed_text`, `test_overlap_label_shows_a_whole_percentage`; `test_app.py`: `test_match_shows_evidence_then_overlap_with_the_caption` |
| AC17 | Job text with no dictionary skill: message, no percentage; resume with none: every skill missing; no job text asks for it (2); no saved resume asks for one; wrong types. Screen: a quick-path application with no job text shows the message and no overlap | `test_matching.py`: `test_job_text_with_no_dictionary_skill_*`, `test_resume_with_no_dictionary_skill_*`, `test_application_with_no_job_text_asks_for_it`, `test_no_saved_resume_asks_for_one`, `test_text_of_the_wrong_type_gives_a_message`; `test_app.py`: `test_match_with_no_job_text_asks_for_it` |
| AC18 | Labelled set meets the size rules (48 passages, 92 skills, 16 short-name, 11 negation); the script reports precision and recall for both splits | `test_skills.py`: `test_labelled_set_meets_the_size_rules`, `test_evaluation_script_reports_precision_and_recall_for_both_splits`; figures above |
| AC19 | Hand-counted scenario; 30 generated applications against a plain SQL recount; the demo sample's funnel equals a recount made straight from `data/sample/applications.csv` and `status_moves.csv` (Applied 16, Screening 6, Interview 4, Offer 1; ended Rejected 5, Withdrawn 1, No reply 2) | `test_reports.py`: `test_funnel_counts_ever_reached_and_ended`, `test_funnel_and_rates_equal_a_plain_sql_recount`, `test_demo_funnel_equals_a_recount_of_the_sample_files` |
| AC20 | Weeks start Monday, empty weeks 0; one application. Screen: bar chart with a value on every bar | `test_reports.py`: `test_applications_per_week_start_monday_and_fill_empty_weeks`, `test_one_applied_application`; `test_app.py`: `test_every_page_renders_in_demo_mode_with_the_overdue_count[Dashboard]` |
| AC21 | Total rates and median days to reply; by source with blank as Unknown; by month; plain SQL recount. Screen: rates shown as counts | `test_reports.py`: `test_total_rates_and_median_days_to_reply`, `test_rates_by_source_with_blank_source_as_unknown`, `test_rates_by_month_of_applied_date`, `test_funnel_and_rates_equal_a_plain_sql_recount`; `test_app.py`: `test_dashboard_shows_funnel_and_rates_with_counts` |
| AC22 | 9 in total: counts and the note; 10: a percentage; same at 9 and 10 in one source. Screen: LinkedIn (10) shows a percentage, every smaller source shows counts only | `test_reports.py`: `test_total_of_9_shows_counts_only_with_the_note`, `test_total_of_10_shows_a_percentage`, `test_rule_applies_to_each_source`; `test_app.py`: `test_dashboard_shows_funnel_and_rates_with_counts` |
| AC23 | Zero applications; one with no history change; one applied; all in one source. Screen: after delete-all the Dashboard shows "No applications yet" with no error | `test_reports.py`: `test_zero_applications_*`, `test_one_saved_application_*`, `test_one_applied_application`, `test_all_applications_in_one_source`; `test_app.py`: `test_delete_needs_the_exact_word` |
| AC24 | Every field in order, one row per application and per history row, NULL as empty cell; `=HYPERLINK("http://x","y")`, `+`, `-`, `@` text exported with a leading `'`; dates untouched; empty database gives header only | `test_csv_io.py`: `test_export_has_every_field_and_one_row_per_application`, `test_history_export_has_one_row_per_history_row`, `test_formula_text_is_exported_inert`, `test_export_of_empty_database_is_header_only` |
| AC24 (screen) | Settings page has "Download applications (CSV)" and "Download status history (CSV)" and renders with no error | `test_app.py`: `test_every_page_renders_in_demo_mode_with_the_overdue_count[Settings]` |
| AC25 | Export then import into an empty database gives the same applications (including formula text, multi-line text, NULL dates); template header imports once filled; 8 bad rows each listed with row number and one reason, rows_ok + rows_rejected = data rows; one first history row per imported row; duplicates (existing and within the file) skipped and listed; blank lines skipped with spreadsheet row numbers; Windows-1252 file read; empty, blank-only, header-only, `.xlsx`, `.txt`, renamed PNG, missing columns, unreadable bytes, a semicolon-separated file (its own message) and 5 MB + 1 byte ("5.01 MB", size rounded up so it never shows as 5.00) refused with a message and nothing saved; a header with both commas and semicolons gets the missing-columns message; exactly 5 MB accepted | `test_csv_io.py`: `test_export_then_import_*`, `test_template_*`, `test_each_bad_row_*`, `test_imported_rows_*`, `test_imported_row_is_stored_as_given_*`, `test_duplicates_*`, `test_header_names_*`, `test_blank_lines_*`, `test_windows_excel_encoding_is_read`, `test_bad_files_give_a_message_and_save_nothing` (10 cases), `test_size_is_rounded_up_so_an_oversize_file_never_shows_as_5_00`, `test_a_header_with_semicolons_and_commas_gets_the_missing_columns_message`, `test_a_file_of_exactly_5_mb_is_accepted` |
| AC25 (screen) | Before a file is chosen the import section shows the dates caption and "Choose a CSV file to enable Import."; a CSV with one good row and one row with no company, uploaded on Settings: the caption goes, "Import finished: 1 imported, 1 rejected." and the report lists row 3 with "Company is required." | `test_app.py`: `test_csv_import_shows_the_per_row_report` |
| AC26 (logic) | Exactly `DELETE` empties all five tables; empty, `delete`, `Delete`, leading or trailing space, `yes` and `None` delete nothing, each with "Nothing was deleted. Type exactly DELETE (capital letters, no spaces) to confirm." | `test_csv_io.py`: `test_delete_with_the_exact_word_empties_every_table`, `test_anything_else_deletes_nothing` (7 cases) |
| AC26 (screen) | Typing `delete` shows "Nothing was deleted..." and keeps 18 applications; typing `DELETE` empties the database | `test_app.py`: `test_delete_needs_the_exact_word` |
| AC27 (data and logic) | `DEMO_MODE` / `JOBS_DB_PATH` rule (13 cases) and default path; demo loads 18 applications, every status, one resume, 10+ applications past Saved in one source, chronological histories; overdue (3, 3, 5, 7 days) and due-today follow-ups on three different "today" dates; dates shifted by the days since 2026-12-05; a demo add, status change and delete-all leave the sample files' hashes unchanged and a new session restores the sample; local mode persists in the file and loads no sample; sample companies use made-up words and every email and link is on `example.com` | `test_demo.py` (all) |
| AC27 (notice) | "Use sample files only. This demo shares a public server." on the Match and Settings pages (the upload pages) in demo mode | `test_app.py`: `test_upload_pages_show_the_demo_notice` (2) |
| AC28 | Outbound connection and DNS lookup blocked in every test (autouse fixture); `jobs` imports with `anthropic` unimportable | `conftest.py` `block_network`; `test_no_network.py` (all) |
| AC29 | `.github/workflows/ci.yml` runs `ruff check .` and `pytest -q` on Python 3.12 for every push to `main` and every pull request; it sets no secret, and the tests block the network (`conftest.py`), so CI makes no network call in the tests (pip downloads the pinned packages before them). Green or red is shown on the pull request on GitHub, not recorded here | document: `.github/workflows/ci.yml`; `conftest.py` `block_network` |
| AC30 | Settings shows the "AI suggestions (optional)" section, "AI: **Off**", a switch that is off (disabled in the demo and with no key), the data notice and the limitations ("not a hiring score"). Parameterised SQL: code review in `docs/controls.md` | `test_app.py`: `test_settings_shows_ai_off_and_disabled`; `test_app_ai.py`: `test_no_key_disables_the_switch_with_the_message` |

Schema: all five tables and their columns match the plan, `ai_log` has no text column, the
schema can run twice, an unknown status is refused by the database (`test_db.py`).

Extras:

| AC | What is checked | Tests |
|---|---|---|
| AC31 (logic) | No key, key in `.env` but switch off, key in the environment and switch on, empty key; `.env` parsing; the key is never in a result, log row or the database file; `call_model` without the optional package | `test_ai.py`: `test_no_key_means_ai_is_off`, `test_key_in_env_file_but_switch_off`, `test_key_in_environment_and_switch_on`, `test_empty_key_in_env_file_counts_as_no_key`, `test_read_env_file_skips_comments_and_strips_quotes`, `test_key_never_in_result_log_or_database`, `test_call_model_without_the_optional_package` |
| AC31 (screen) | No key: switch disabled and off, "AI: **Off**", "No API key found.", the "AI can be wrong" warning, and the Match page shows "No API key found", the hint on how to turn AI on, and the saved example. Key found but `anthropic` not installed: Settings shows "The optional AI package is not installed..." next to the switch (gone once it is installed). Key but switch off: switch enabled and off, Match shows the switched-off message and the example. Key and switch on: the live flow. The fake key is in no text element of the Match or Settings pages and not in the database file | `test_app_ai.py`: `test_no_key_disables_the_switch_with_the_message`, `test_key_but_switch_off_shows_the_example_only`, `test_settings_says_when_the_ai_package_is_missing`, `test_the_key_never_appears_on_the_page_or_in_the_database`; `test_ai.py`: `test_package_installed_follows_find_spec` |
| AC32 | 3 email forms, 9 phone forms (the 6 from the AC plus `+60123456789`, `012.345.6789`, `07-123 4567`), 2 IC forms, 3 passport-like numbers, 5 link forms (trailing full stop kept outside), 7 address forms (Jalan, Lorong, Lrg, Taman, postcode and city, two street-and-number) each replaced by its placeholder and counted; 11 ordinary texts kept unchanged (2021, "3 years", "RM 5,000", RM500000, year ranges, dates, percentages, ISO 27001, PL-300, `Node.js/React`, `ASP.NET/C#`); a full address line and counts per kind; a placeholder already in the text not counted; the sample resume loses every contact detail and keeps skills, the name and employers (stated limit); empty text; 7 long repetitive inputs (40,000+ characters) each under 2 seconds | `test_redact.py` (all) |
| AC33 | Local mode, made-up key, fake provider: the preview boxes hold the redacted demo resume (no email, phone or IC; `[EMAIL]` and `[ID]` present) and job text (no email); counts table shows 1 email in the resume; Send disabled until the box is ticked; Cancel gives zero calls, no `ai_log` row and "Cancelled. Nothing was sent."; after editing both boxes and ticking, Send gives exactly one call whose user message contains each edited text exactly and none of the email, phone, IC or the removed name; `<<<`/`>>>` typed into a box is refused with zero calls. Logic: the confirmed text is sent once, exactly | `test_app_ai.py`: `test_preview_is_redacted_and_cancel_sends_nothing`, `test_confirmed_text_is_sent_once_exactly_as_edited`, `test_markers_typed_into_the_preview_are_refused`; `test_ai.py`: `test_confirmed_text_is_sent_exactly_once` |
| AC34 | 7 provider failures (key rejected, rate limit, retired model 404, server 529, other 400, timeout, no connection), refusal, 30 s timeout and `max_retries=1`, 10 bad replies, "no evidence" reply: plain message, no suggestions; the key-rejected message names `ANTHROPIC_API_KEY` and both places it can be set | `test_ai.py`: `test_key_rejected_message_names_the_setting_and_both_places`, `test_each_provider_failure_gives_a_plain_message`, `test_refusal_gives_a_plain_message`, `test_call_model_settings_and_reply_text`, `test_bad_reply_gives_message_and_no_suggestions`, `test_no_evidence_reply` |
| AC35 | Invented quote, skill, "10 years" and year dropped, valid one kept, each dropped one explained with what was not found ("...: Tableau", "...: 10"); "all dropped" only when every suggestion failed; quote compared after normalising; quote must come from one line; number already in the line allowed. Screen: one kept and one dropped suggestion, with "1 suggestion dropped: adds a number or year not in its quoted line (1)." and the dropped one listed with "Dropped because: ...: 10" (no Accept); a reply whose only suggestion is dropped shows "All suggestions were dropped by the checks, so none is shown." and no Accept button; the demo shows "Dropped suggestions (1)" | `test_ai.py`: `test_valid_suggestion_kept_and_invented_ones_dropped`, `test_all_dropped_only_when_every_suggestion_failed`, `test_quote_compared_after_normalising_spaces_and_case`, `test_quote_must_come_from_one_resume_line`, `test_number_already_in_the_line_is_allowed`, `test_nothing_dropped_gives_empty_summary`; `test_app_ai.py`: `test_results_change_nothing_until_accept_and_accept_only_fills_the_copy_box`, `test_all_dropped_says_so_plainly`, `test_demo_shows_the_saved_example_and_never_calls_the_provider` |
| AC36 | The AC36 sentence appears only inside the job markers; markers in pasted text neutralised; a reply that obeys is dropped | `test_ai.py`: `test_injection_appears_only_inside_the_job_delimiters`, `test_delimiters_inside_pasted_text_are_neutralised`, `test_reply_that_obeys_the_injection_is_dropped` |
| AC37 | The kept suggestion is labelled "AI suggestion, can be wrong, check every line" with Accept and Reject; after the run the copy box says "(nothing accepted yet)" and the `resumes` and `applications` tables are unchanged; after Accept the copy box holds the suggested text, the tables are still unchanged, and `ai_log` has accepted 1, rejected 0 | `test_app_ai.py`: `test_results_change_nothing_until_accept_and_accept_only_fills_the_copy_box` |
| AC38 | No free-text column; one row per call with counts and no content (database file searched); counts must be whole numbers; the database refuses negative counts | `test_ai.py`: `test_ai_log_has_no_free_text_column`, `test_one_log_row_per_call_with_counts_and_no_content`, `test_feedback_counts_must_be_whole_numbers`, `test_ai_log_refuses_negative_counts_in_the_database` |
| AC39 | Logic: the saved example never calls the provider. Screen: demo mode with a key in the environment and `ai.call_model` set to fail the test if called: the switch is disabled, Compare shows the "AI wording suggestions (optional)" section with "Example output (saved, not a live AI call)", 2 labelled suggestions and the dropped message; no "Prepare" button; no `ai_log` row | `test_ai.py`: `test_example_output_never_calls_the_provider`; `test_app_ai.py`: `test_demo_shows_the_saved_example_and_never_calls_the_provider` |
| AC40 | Metrics on a known small set; runner on a small saved set; empty rates are zero; a missing saved reply is an error; live run refused without a key; the set meets the AC40 shape; the committed results are labelled as fixtures | `test_ai_eval.py` (all) |
| AC41 (code) | Prompt file carries the version in its name; the model name is in `ai.py` only; prompt version and model saved in `ai_log`. Rerun-before-change and the retired-model message: `docs/maintenance.md` | `test_ai.py`: `test_prompt_file_carries_the_version_in_its_name`, `test_model_name_is_set_in_one_place_only`, `test_one_log_row_per_call_with_counts_and_no_content` |
| AI input checks | Empty, blank, None, a number and over 40,000 characters refused before any call or log row; the refusal gives the actual count ("The resume text is 40,001 characters, longer than the 40,000 limit"). Screen: the preview states the 40,000 limit and the current count of each box | `test_ai.py`: `test_bad_input_refused_before_any_call`; `test_app_ai.py`: `test_preview_is_redacted_and_cancel_sends_nothing` |
| AC42 | The file lists the same (company, role) set as `due_followups` for the same day on the demo sample (4 overdue, 1 due today); an empty database gives "No follow-ups due today"; a missing database gives a message on stderr, exit code 1, and creates neither the database nor the output folder; a file that is not a database gives a message and exit code 1; `main` writes today's file | `test_followups_daily.py`: `test_file_lists_the_same_items_as_the_follow_ups_page`, `test_no_follow_ups_gives_the_message`, `test_missing_database_gives_a_message_and_a_non_zero_exit`, `test_a_file_that_is_not_a_database_gives_a_message`, `test_main_writes_the_file_for_today` |
| AC43 | Running twice on one day gives one file with the same content. The `schtasks` create, query, run and delete commands are in `docs/deployment.md` (not run: creating the job is the user's choice) | `test_followups_daily.py`: `test_running_twice_on_one_day_replaces_the_file` |
