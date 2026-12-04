-- Job Application Tracker: full data model (plan section 7).
-- All five tables are created up front so later features never need a migration.
-- Dates are ISO text YYYY-MM-DD. Safe to run more than once (IF NOT EXISTS).
-- The status and source lists here must match src/jobs/status.py and applications.py;
-- the CHECK constraints are a second line of defence behind the Python checks.

CREATE TABLE IF NOT EXISTS applications (
    id             INTEGER PRIMARY KEY,
    company        TEXT NOT NULL CHECK (company <> ''),
    role           TEXT NOT NULL CHECK (role <> ''),
    location       TEXT NOT NULL DEFAULT '',
    source         TEXT NOT NULL DEFAULT '' CHECK (source IN (
                       '', 'LinkedIn', 'Company site', 'Referral', 'Job board', 'Agency', 'Other')),
    link           TEXT NOT NULL DEFAULT '',
    job_text       TEXT NOT NULL DEFAULT '',
    applied_date   TEXT,                       -- empty until the user applies
    status         TEXT NOT NULL CHECK (status IN (
                       'Saved', 'Applied', 'Screening', 'Interview', 'Offer', 'Rejected',
                       'Withdrawn', 'No reply')),
    follow_up_date TEXT,                       -- empty when no follow-up is due
    notes          TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_applications_follow_up ON applications (follow_up_date);

-- One row per status change; the first row of an application has from_status NULL.
CREATE TABLE IF NOT EXISTS status_history (
    id             INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    from_status    TEXT,
    to_status      TEXT NOT NULL,
    changed_at     TEXT NOT NULL               -- ISO date of the change
);

CREATE INDEX IF NOT EXISTS idx_history_application ON status_history (application_id);

CREATE TABLE IF NOT EXISTS resumes (
    id           INTEGER PRIMARY KEY,
    version_name TEXT NOT NULL UNIQUE,
    text         TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS match_results (
    id             INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    resume_id      INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    matched        TEXT NOT NULL,              -- JSON list of matched skill names
    missing        TEXT NOT NULL,              -- JSON list of missing skill names
    similarity     REAL CHECK (similarity BETWEEN 0 AND 1),
    method_version TEXT NOT NULL,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Counts only: no resume, job or suggestion text is ever stored here (AC38).
CREATE TABLE IF NOT EXISTS ai_log (
    id             INTEGER PRIMARY KEY,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    prompt_version TEXT    NOT NULL,
    model          TEXT    NOT NULL,
    input_chars    INTEGER NOT NULL CHECK (input_chars >= 0),
    accepted_count INTEGER NOT NULL DEFAULT 0 CHECK (accepted_count >= 0),
    rejected_count INTEGER NOT NULL DEFAULT 0 CHECK (rejected_count >= 0)
);
