-- Named queries used by src/jobs/db.py. Each block starts with "-- name: <name>".
-- Every value comes in through a :name placeholder, never by building SQL text.

-- name: insert_application
INSERT INTO applications (company, role, location, source, link, job_text, applied_date,
                          status, follow_up_date, notes)
VALUES (:company, :role, :location, :source, :link, :job_text, :applied_date,
        :status, :follow_up_date, :notes);

-- name: update_application
UPDATE applications
SET company = :company, role = :role, location = :location, source = :source,
    link = :link, job_text = :job_text, applied_date = :applied_date, status = :status,
    follow_up_date = :follow_up_date, notes = :notes
WHERE id = :id;

-- name: get_application
SELECT * FROM applications WHERE id = :id;

-- name: list_applications
-- A filter left as NULL (or an empty search) matches everything. The search is a
-- case-insensitive "contains" on company or role.
SELECT id, company, role, location, source, status, applied_date, follow_up_date
FROM applications
WHERE (:status IS NULL OR status = :status)
  AND (:source IS NULL OR source = :source)
  AND (:search = ''
       OR instr(lower(company), lower(:search)) > 0
       OR instr(lower(role), lower(:search)) > 0)
ORDER BY id DESC;

-- name: count_applications
SELECT COUNT(*) FROM applications;

-- name: insert_history
INSERT INTO status_history (application_id, from_status, to_status, changed_at)
VALUES (:application_id, :from_status, :to_status, :changed_at);

-- name: history_newest_first
SELECT id, from_status, to_status, changed_at
FROM status_history
WHERE application_id = :application_id
ORDER BY changed_at DESC, id DESC;

-- name: follow_ups_on_or_before
-- ISO dates sort as text, so a text comparison is a date comparison.
SELECT id, company, role, status, follow_up_date
FROM applications
WHERE follow_up_date IS NOT NULL AND follow_up_date <= :today
ORDER BY follow_up_date, id;

-- name: export_applications
SELECT id, company, role, location, source, link, job_text, applied_date, status,
       follow_up_date, notes
FROM applications
ORDER BY id;

-- name: export_history
SELECT id, application_id, from_status, to_status, changed_at
FROM status_history
ORDER BY id;

-- name: application_keys
-- Company, role and applied date of every application, for the import duplicate check.
SELECT company, role, applied_date FROM applications;

-- name: insert_resume
INSERT INTO resumes (version_name, text) VALUES (:version_name, :text);

-- name: delete_all
-- Run as one script: every table is emptied, or none is (BEGIN ... COMMIT).
BEGIN;
DELETE FROM match_results;
DELETE FROM ai_log;
DELETE FROM status_history;
DELETE FROM resumes;
DELETE FROM applications;
COMMIT;

-- name: get_resume
SELECT id, version_name, text, created_at FROM resumes WHERE id = :id;

-- name: list_resumes
SELECT id, version_name, created_at FROM resumes ORDER BY id DESC;

-- name: insert_match_result
INSERT INTO match_results (application_id, resume_id, matched, missing, similarity,
                           method_version)
VALUES (:application_id, :resume_id, :matched, :missing, :similarity, :method_version);

-- name: applications_for_report
SELECT id, source, status, applied_date FROM applications ORDER BY id;

-- name: all_history
SELECT application_id, from_status, to_status, changed_at
FROM status_history
ORDER BY application_id, changed_at, id;

-- name: insert_ai_log
INSERT INTO ai_log (prompt_version, model, input_chars)
VALUES (:prompt_version, :model, :input_chars);

-- name: update_ai_log_counts
UPDATE ai_log SET accepted_count = :accepted, rejected_count = :rejected WHERE id = :id;
