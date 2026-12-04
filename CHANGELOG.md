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
