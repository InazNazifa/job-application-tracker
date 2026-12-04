"""Saved resumes (AC10, save part). The text comes from jobs.documents, which has already
checked the file or pasted text; this module only stores it under a unique version name."""

import sqlite3

from jobs import db
from jobs.errors import InputError

MAX_VERSION_NAME = 100


def save_resume(conn: sqlite3.Connection, version_name: str, text: str) -> int:
    """Save a resume under a new version name and return its id. A name that is already
    used is refused with a message and nothing is saved."""
    if not isinstance(version_name, str) or not version_name.strip():
        raise InputError("Give the resume a version name, for example 'Analyst v1'.")
    version_name = version_name.strip()
    if len(version_name) > MAX_VERSION_NAME:
        raise InputError(f"The version name is longer than {MAX_VERSION_NAME} characters.")
    if not isinstance(text, str) or not text.strip():
        raise InputError("The resume has no text to save.")
    try:
        with conn:
            return db.insert_resume(conn, version_name, text)
    except sqlite3.IntegrityError:
        # The UNIQUE constraint on version_name is the check, so two saves cannot race past it.
        raise InputError(
            f"A resume named '{version_name}' already exists. Choose another version name."
        ) from None


def list_resumes(conn: sqlite3.Connection) -> list[dict]:
    """id, version_name and created_at of each saved resume, newest first."""
    return db.list_resumes(conn)


def get_resume(conn: sqlite3.Connection, resume_id: int) -> dict:
    resume = db.get_resume(conn, resume_id)
    if resume is None:
        raise InputError(f"Resume {resume_id} was not found.")
    return resume
