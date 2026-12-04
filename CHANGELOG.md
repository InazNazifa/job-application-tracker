# Changelog

## [Unreleased]

- Repository scaffold, CI.
- Application register (add, edit, list, filter, search) with input checks, allowed status
  moves, status history and applied/follow-up date rules; follow-ups (overdue and due today,
  mark done, postpone, overdue count); full database schema; network-blocked test suite.
- CSV export of applications and status history with formula escaping; CSV import with a
  template, per-row reasons, duplicate skipping and file checks; delete all data with typed
  DELETE confirmation.
