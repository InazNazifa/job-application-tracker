"""Compare a resume with a job text (AC15-AC17).

Required skills are the dictionary skills found (not negated) in the job text. Each one is
either matched, with the resume line and the job line as evidence, or missing, with the
job line that asked for it. Skills the resume mentions only in negated form are listed
separately. The rough text overlap comes last and is never a hiring score.
"""

import json
import sqlite3
from dataclasses import dataclass

from jobs import db
from jobs.applications import get_application
from jobs.errors import InputError
from jobs.resumes import get_resume
from jobs.similarity import text_overlap
from jobs.skills import Skill, detect_skills

# Saved with every result, so an old result can be told apart after the method changes.
METHOD_VERSION = "skills-dictionary+tfidf-v1"

OVERLAP_CAPTION = "This is not a hiring score and says nothing about your chances."
NO_JOB_SKILLS_MESSAGE = "No skills from the dictionary were found in this job text"
NO_RESUME_SKILLS_MESSAGE = (
    "No skills from the dictionary were found in this resume, "
    "so every required skill is shown as missing."
)
NO_JOB_TEXT_MESSAGE = (
    "This application has no job description. Add the job text to the application first."
)
NO_RESUME_MESSAGE = "No resume saved yet. Add a resume first."


@dataclass
class MatchedSkill:
    skill: str
    resume_line: str
    job_line: str


@dataclass
class MissingSkill:
    skill: str
    job_line: str


@dataclass
class NegatedSkill:
    """A skill the resume mentions only in negated form ("mentioned but negated")."""

    skill: str
    resume_line: str


@dataclass
class MatchReport:
    matched: list[MatchedSkill]
    missing: list[MissingSkill]
    negated: list[NegatedSkill]
    similarity: float | None  # 0-1; None when the job text has no dictionary skill
    message: str | None  # a note to show above the result, or None

    @property
    def overlap_label(self) -> str | None:
        """The text "Rough text overlap: NN%", or None when there is no result to show."""
        if self.similarity is None:
            return None
        return f"Rough text overlap: {round(self.similarity * 100)}%"


def compare(job_text: str, resume_text: str, skills: list[Skill]) -> MatchReport:
    """Compare one job text with one resume text. Raise InputError if either is empty."""
    if not isinstance(job_text, str) or not job_text.strip():
        raise InputError(NO_JOB_TEXT_MESSAGE)
    if not isinstance(resume_text, str) or not resume_text.strip():
        raise InputError(NO_RESUME_MESSAGE)

    job = detect_skills(job_text, skills)
    resume = detect_skills(resume_text, skills)
    negated = [NegatedSkill(skill, line) for skill, line in resume.negated.items()]
    if not job.found:
        # No 0% here: with nothing required there is no result to give (AC17).
        return MatchReport([], [], negated, similarity=None, message=NO_JOB_SKILLS_MESSAGE)

    # Both lists keep the order in which the job text asks for the skills.
    matched = [
        MatchedSkill(skill, resume.found[skill], job_line)
        for skill, job_line in job.found.items()
        if skill in resume.found
    ]
    missing = [
        MissingSkill(skill, job_line)
        for skill, job_line in job.found.items()
        if skill not in resume.found
    ]
    message = None if resume.found else NO_RESUME_SKILLS_MESSAGE
    return MatchReport(matched, missing, negated, text_overlap(resume_text, job_text), message)


def run_match(
    conn: sqlite3.Connection, app_id: int, resume_id: int | None, skills: list[Skill]
) -> MatchReport:
    """Compare a saved application's job text with a saved resume and save the result.
    A comparison with no required skills has no result, so nothing is saved for it."""
    if resume_id is None:
        raise InputError(NO_RESUME_MESSAGE)
    application = get_application(conn, app_id)
    resume = get_resume(conn, resume_id)
    report = compare(application["job_text"], resume["text"], skills)
    if report.similarity is not None:
        save_result(conn, app_id, resume_id, report)
    return report


def save_result(conn: sqlite3.Connection, app_id: int, resume_id: int, report: MatchReport) -> int:
    values = {
        "application_id": app_id,
        "resume_id": resume_id,
        "matched": json.dumps([item.skill for item in report.matched]),
        "missing": json.dumps([item.skill for item in report.missing]),
        "similarity": report.similarity,
        "method_version": METHOD_VERSION,
    }
    with conn:
        return db.insert_match_result(conn, values)
