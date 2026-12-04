# Testing

## How to run

```
.venv/Scripts/python -m pytest -q     # Windows; on Linux/macOS: .venv/bin/python -m pytest -q
.venv/Scripts/ruff check .
```

Tests use an in-memory SQLite database (`db.connect(":memory:")`), or a temporary file when a
test checks that data survives a reload. Every test runs with the network blocked
(`tests/conftest.py`). Dates are fixed (today = 2026-12-05), never the system clock. CI runs both
commands on every push and pull request (`.github/workflows/ci.yml`).

## Latest results

Run 2026-12-05 on branch `issue-6-7-12-csv-demo-redact` (from `main` at `c8bd11d`), Windows 10,
Python 3.12.14, pytest 9.2.0, ruff 0.17.6, `anthropic` not installed.

```
python -m pytest -q    260 passed in 1.40s
ruff check .           All checks passed!
```

| File | Tests |
|---|---|
| `test_status.py` | 71 |
| `test_applications.py` | 43 |
| `test_csv_io.py` | 31 |
| `test_demo.py` | 24 |
| `test_redact.py` | 51 |
| `test_followups.py` | 28 |
| `test_db.py` | 7 |
| `test_no_network.py` | 4 |
| `test_smoke.py` | 1 |

## Acceptance criteria to tests

| AC | What is checked | Tests |
|---|---|---|
| AC1 | Full record and quick-path record read back unchanged; empty company or role refused, nothing saved | `test_applications.py`: `test_full_record_reads_back_unchanged`, `test_quick_path_needs_only_company_role_source_and_status`, `test_missing_company_or_role_is_refused_and_nothing_saved` |
| AC2 | Bad link, 20,001-character job text, invalid or future date, unknown source, wrong type: plain message, nothing saved; limits inclusive; `DD/MM/YYYY` accepted; `<script>` and SQL-injection text stored exactly | `test_applications.py`: `test_bad_input_gives_a_plain_message_and_saves_nothing` (11 cases), `test_limits_are_inclusive`, `test_dates_accept_iso_day_first_and_date_objects`, `test_risky_text_is_stored_exactly_as_typed` |
| AC3 (logic) | List with table columns; filter by status, source, both; case-insensitive search of company or role; wildcards are plain text; empty and no-match messages; edit notes, follow-up date, location | `test_applications.py`: `test_list_*`, `test_filter_by_status_and_source`, `test_search_*`, `test_empty_database_and_no_match_messages`, `test_edit_*` |
| AC4 | Exactly 8 statuses; moves match Assumption 6; all 22 allowed moves succeed; all 42 other moves refused with no change to application or history; message lists allowed next statuses | `test_status.py` (all) |
| AC5 | First history row from nothing; 4 changes give 5 rows newest first; refused move adds no row | `test_applications.py`: `test_history_has_a_row_per_change_newest_first`, `test_first_history_row_is_from_nothing_to_the_starting_status` |
| AC6 | Move to Applied sets blank applied date to today and follow-up +7; keeps existing applied date; Offer/Rejected/Withdrawn clear follow-up; follow-up editable to on or after applied date | `test_applications.py`: `test_moving_to_applied_*`, `test_adding_as_applied_*`, `test_closing_statuses_clear_the_follow_up_date`, `test_follow_up_can_be_edited_to_the_applied_date_but_not_before` |
| AC7 | Day before / same day / day after; only Applied, Screening, Interview listed; overdue and due-today split, oldest first, days overdue | `test_followups.py`: `test_day_before_same_day_and_day_after`, `test_followed_up_statuses_are_listed`, `test_other_statuses_are_never_listed`, `test_split_and_oldest_first` |
| AC8 | Mark done clears date and adds note, persists after reopening the file; postpone 1-30 days from today persists; 0, negative, 31, text, empty, decimal, boolean refused | `test_followups.py`: `test_mark_done_*`, `test_postpone_moves_the_date_from_today_and_survives_reload`, `test_bad_postpone_is_refused_and_changes_nothing` |
| AC9 (logic) | Overdue count and "0 overdue" label; due-today not counted | `test_followups.py`: `test_sidebar_label_shows_zero_overdue`, `test_split_and_oldest_first` |
| AC24 | Every field in order, one row per application and per history row, NULL as empty cell; `=HYPERLINK("http://x","y")`, `+`, `-`, `@` text exported with a leading `'`; dates untouched; empty database gives header only | `test_csv_io.py`: `test_export_has_every_field_and_one_row_per_application`, `test_history_export_has_one_row_per_history_row`, `test_formula_text_is_exported_inert`, `test_export_of_empty_database_is_header_only` |
| AC25 | Export then import into an empty database gives the same applications (including formula text, multi-line text, NULL dates); template header imports once filled; 8 bad rows each listed with row number and one reason, rows_ok + rows_rejected = data rows; one first history row per imported row; duplicates (existing and within the file) skipped and listed; blank lines skipped with spreadsheet row numbers; Windows-1252 file read; empty, blank-only, header-only, `.xlsx`, `.txt`, renamed PNG, missing columns, unreadable bytes and 5 MB + 1 byte refused with a message and nothing saved; exactly 5 MB accepted | `test_csv_io.py`: `test_export_then_import_*`, `test_template_*`, `test_each_bad_row_*`, `test_imported_rows_*`, `test_imported_row_is_stored_as_given_*`, `test_duplicates_*`, `test_header_names_*`, `test_blank_lines_*`, `test_windows_excel_encoding_is_read`, `test_bad_files_give_a_message_and_save_nothing` (9 cases), `test_a_file_of_exactly_5_mb_is_accepted` |
| AC26 (logic) | Exactly `DELETE` empties all five tables; empty, `delete`, `Delete`, leading or trailing space, `yes` and `None` delete nothing | `test_csv_io.py`: `test_delete_with_the_exact_word_empties_every_table`, `test_anything_else_deletes_nothing` (7 cases) |
| AC27 (data and logic) | `DEMO_MODE` / `JOBS_DB_PATH` rule (13 cases) and default path; demo loads 18 applications, every status, one resume, 10+ applications past Saved in one source, chronological histories; overdue (3, 3, 5, 7 days) and due-today follow-ups on three different "today" dates; dates shifted by the days since 2026-12-05; a demo add, status change and delete-all leave the sample files' hashes unchanged and a new session restores the sample; local mode persists in the file and loads no sample; sample companies use made-up words and every email and link is on `example.com` | `test_demo.py` (all) |
| AC28 | Outbound connection and DNS lookup blocked in every test (autouse fixture); `jobs` imports with `anthropic` unimportable | `conftest.py` `block_network`; `test_no_network.py` (all) |

Schema: all five tables and their columns match the plan, `ai_log` has no text column, the
schema can run twice, an unknown status is refused by the database (`test_db.py`).

Extras:

| AC | What is checked | Tests |
|---|---|---|
| AC32 | 3 email forms, 9 phone forms (the 6 from the AC plus `+60123456789`, `012.345.6789`, `07-123 4567`), 2 IC forms, 3 passport-like numbers, 5 link forms (trailing full stop kept outside), 7 address forms (Jalan, Lorong, Lrg, Taman, postcode and city, two street-and-number) each replaced by its placeholder and counted; 11 ordinary texts kept unchanged (2021, "3 years", "RM 5,000", RM500000, year ranges, dates, percentages, ISO 27001, PL-300, `Node.js/React`, `ASP.NET/C#`); a full address line and counts per kind; a placeholder already in the text not counted; the sample resume loses every contact detail and keeps skills, the name and employers (stated limit); empty text; 7 long repetitive inputs (40,000+ characters) each under 2 seconds | `test_redact.py` (all) |
