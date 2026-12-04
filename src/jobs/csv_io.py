"""CSV export and import of applications, and "delete all my data" (AC24-AC26).

Export writes two CSV files, applications and status history, with every field. Import reads
an applications CSV with the same columns (so an export can be imported again) and checks each
row with the same checks as the Add form (`applications.clean_form`).
"""

import csv
import io
import math
import sqlite3
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from jobs import db
from jobs.applications import ApplicationForm, clean_form
from jobs.errors import InputError
from jobs.status import check_status

MAX_FILE_BYTES = 5 * 1024 * 1024  # AC25: 5 MB (counted as 1 MB = 1024 x 1024 bytes)
APPLICATION_FIELDS = ("id", *db.APPLICATION_COLUMNS)
HISTORY_FIELDS = ("id", "application_id", "from_status", "to_status", "changed_at")
# Columns read on import. "id" is not one: imported rows always get new ids.
TEMPLATE_FIELDS = db.APPLICATION_COLUMNS
REQUIRED_FIELDS = ("company", "role", "status")
FORM_FIELDS = tuple(name for name in TEMPLATE_FIELDS if name != "status")
# A cell starting with one of these can run as a formula in Excel or Google Sheets.
# Tab and carriage return are included because spreadsheets also act on them (OWASP advice).
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
DELETE_WORD = "DELETE"
DATES_HINT = "Dates: YYYY-MM-DD, or DD/MM/YYYY (day first)."
SEMICOLON_MESSAGE = ("This file seems to use semicolons (;) between values. Save it as "
                     "comma-separated CSV and try again.")
DUPLICATE_REASON = "Duplicate: an application with the same company, role and applied date exists."


# ---------- export (AC24) ----------

def escape_formula(value):
    """Put a ' in front of text a spreadsheet would run as a formula, so it shows as text."""
    if isinstance(value, str) and value.startswith(FORMULA_START):
        return "'" + value
    return value


def to_csv_bytes(fields: tuple[str, ...], rows: list[dict]) -> bytes:
    """UTF-8 CSV with a byte-order mark, so Excel shows non-English text correctly.
    Empty (NULL) values are written as empty cells."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: escape_formula(value) for key, value in row.items()})
    return out.getvalue().encode("utf-8-sig")


def export_applications_csv(conn: sqlite3.Connection) -> bytes:
    return to_csv_bytes(APPLICATION_FIELDS, db.export_rows(conn, "export_applications"))


def export_history_csv(conn: sqlite3.Connection) -> bytes:
    return to_csv_bytes(HISTORY_FIELDS, db.export_rows(conn, "export_history"))


def template_csv() -> bytes:
    """The header row only, for the user to fill in (AC25)."""
    return to_csv_bytes(TEMPLATE_FIELDS, [])


# ---------- import (AC25) ----------

@dataclass
class RejectedRow:
    row_number: int  # row as a spreadsheet shows it: the header is row 1
    reason: str
    duplicate: bool = False


@dataclass
class ImportResult:
    data_rows: int
    new_ids: list[int] = field(default_factory=list)
    rejected: list[RejectedRow] = field(default_factory=list)
    ignored_columns: list[str] = field(default_factory=list)

    @property
    def rows_ok(self) -> int:
        return len(self.new_ids)

    @property
    def rows_rejected(self) -> int:
        """Includes duplicates, so rows_ok + rows_rejected always equals data_rows."""
        return len(self.rejected)

    @property
    def duplicates(self) -> list[RejectedRow]:
        return [row for row in self.rejected if row.duplicate]


def read_upload(file_name: str, data: bytes) -> str:
    """Check the uploaded file and return its text. Raises InputError if it is unusable."""
    if Path(file_name).suffix.lower() != ".csv":
        raise InputError(f"'{file_name}' is not a .csv file. Please upload a CSV file.")
    if len(data) > MAX_FILE_BYTES:
        raise InputError(f"The file is over the 5 MB limit ({size_text(len(data))}).")
    if not data.strip():
        raise InputError("The file is empty.")
    # Text files never contain NUL bytes; programs, images and zip files almost always do.
    if b"\x00" in data:
        raise InputError("The file does not look like a text CSV (it contains binary data).")
    try:
        return data.decode("utf-8-sig")  # utf-8-sig also removes Excel's byte-order mark
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1252")  # older Windows Excel "CSV" files
    except UnicodeDecodeError:
        message = "The file does not look like a text CSV (unreadable characters)."
        raise InputError(message) from None


def size_text(size_bytes: int) -> str:
    """Size in MB (same unit as the limit), rounded up to 2 decimals. Rounding up keeps a
    file just over the limit from showing as "5.00 MB"."""
    return f"{math.ceil(size_bytes * 100 / (1024 * 1024)) / 100:.2f} MB"


def read_rows(text: str) -> tuple[list[str], list[tuple[int, list[str]]]]:
    """Split CSV text into the header (lower case) and (row number, values) per data row.
    Blank rows are skipped and not counted as data rows, but still count in row numbers,
    so a row number matches what a spreadsheet shows."""
    try:
        records = list(csv.reader(io.StringIO(text)))
    except csv.Error as problem:
        raise InputError(f"The file could not be read as CSV ({problem}).") from None
    numbered = [(number, values) for number, values in enumerate(records, start=1)
                if any(value.strip() for value in values)]
    if not numbered:
        raise InputError("The file is empty.")
    header = [name.strip().lower() for name in numbered[0][1]]
    missing = [name for name in REQUIRED_FIELDS if name not in header]
    # A semicolon file (Excel with some regional settings) reads as one long column.
    if missing and len(header) == 1 and ";" in header[0]:
        raise InputError(SEMICOLON_MESSAGE)
    if missing:
        raise InputError(f"The file is missing these columns: {', '.join(missing)}. "
                         "Download the template to see the expected columns.")
    rows = numbered[1:]
    if not rows:
        raise InputError("The file has a header row but no data rows.")
    return header, rows


def unescape_formula(value: str) -> str:
    """Undo escape_formula, so an exported file imports back exactly as it was."""
    if value.startswith("'") and value[1:].startswith(FORMULA_START):
        return value[1:]
    return value


def clean_row(header: list[str], values: list[str], today: date) -> dict:
    """Check one row with the Add form's checks; return values ready for the database.
    Raises InputError with the first problem found (one reason per row)."""
    if len(values) != len(header):
        raise InputError(f"The row has {len(values)} values but the header has "
                         f"{len(header)} columns.")
    cells = {name: unescape_formula(value) for name, value in zip(header, values)}
    form = ApplicationForm(**{name: cells.get(name, "") for name in FORM_FIELDS})
    values_for_db = clean_form(form, today)
    status = cells["status"].strip()
    if not status:
        raise InputError("Status is required.")
    check_status(status)
    values_for_db["status"] = status
    return values_for_db


def duplicate_key(company: str, role: str, applied_date: str | None) -> tuple[str, str, str]:
    """Assumption 13: same company, role and applied date, trimmed and case-folded."""
    return company.strip().casefold(), role.strip().casefold(), applied_date or ""


def save_row(conn: sqlite3.Connection, values: dict, today: date) -> int:
    """Insert one checked row and its first history row; return the new id.

    The row is stored as given: the "move to Applied" date rule is not applied, so an
    exported file imports back unchanged. An imported row has no earlier history, so its
    first history row is dated at its applied date (or today when it has none).
    """
    first_day = min(values["applied_date"] or today.isoformat(), today.isoformat())
    app_id = db.insert_application(conn, values)
    db.insert_history(conn, app_id, None, values["status"], first_day)
    return app_id


def import_applications_csv(
    conn: sqlite3.Connection, file_name: str, data: bytes, today: date
) -> ImportResult:
    """Import an applications CSV. Whole-file problems raise InputError and save nothing;
    a bad or duplicate row is listed in the result and the other rows are saved."""
    header, rows = read_rows(read_upload(file_name, data))
    result = ImportResult(data_rows=len(rows))
    result.ignored_columns = [name for name in header
                              if name not in TEMPLATE_FIELDS and name != "id"]
    existing = {duplicate_key(row["company"], row["role"], row["applied_date"])
                for row in db.application_keys(conn)}
    with conn:  # all good rows are saved together
        for row_number, values in rows:
            try:
                values_for_db = clean_row(header, values, today)
            except InputError as problem:
                result.rejected.append(RejectedRow(row_number, str(problem)))
                continue
            key = duplicate_key(values_for_db["company"], values_for_db["role"],
                                values_for_db["applied_date"])
            if key in existing:  # also catches the same row twice in one file
                result.rejected.append(RejectedRow(row_number, DUPLICATE_REASON, duplicate=True))
                continue
            existing.add(key)
            result.new_ids.append(save_row(conn, values_for_db, today))
    return result


# ---------- delete all (AC26) ----------

def delete_all_data(conn: sqlite3.Connection, confirmation: str) -> None:
    """Empty every table, but only when the user typed exactly DELETE."""
    if confirmation != DELETE_WORD:
        raise InputError("Nothing was deleted. Type exactly DELETE (capital letters, no spaces) "
                         "to confirm.")
    db.delete_all(conn)
