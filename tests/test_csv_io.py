"""AC24-AC26: CSV export with formula escaping, CSV import with a row log, delete all."""

import csv
import io
import re
from datetime import date

import pytest

from jobs import db
from jobs.applications import ApplicationForm, add_application, change_status
from jobs.csv_io import (
    APPLICATION_FIELDS,
    DUPLICATE_REASON,
    HISTORY_FIELDS,
    MAX_FILE_BYTES,
    SEMICOLON_MESSAGE,
    TEMPLATE_FIELDS,
    delete_all_data,
    export_applications_csv,
    export_history_csv,
    import_applications_csv,
    size_text,
    template_csv,
)
from jobs.errors import InputError

TODAY = date(2026, 12, 5)
HEADER = ",".join(TEMPLATE_FIELDS)


def read_csv(data: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def make_csv(*rows: str, header: str = HEADER) -> bytes:
    return ("\n".join([header, *rows]) + "\n").encode("utf-8")


def add(conn, company="Contoh Pharma", role="Analyst", status="Applied", **fields):
    form = ApplicationForm(company=company, role=role, **fields)
    return add_application(conn, form, status, TODAY)


def all_applications(conn) -> list[dict]:
    rows = db.export_rows(conn, "export_applications")
    return [{key: value for key, value in row.items() if key != "id"} for row in rows]


def table_counts(conn) -> dict[str, int]:
    tables = ("applications", "status_history", "resumes", "match_results", "ai_log")
    return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}


def fill_every_table(conn) -> None:
    app_id = add(conn)
    resume_id = db.insert_resume(conn, "v1", "Made-up resume text")
    conn.execute("INSERT INTO match_results (application_id, resume_id, matched, missing, "
                 "method_version) VALUES (?, ?, '[]', '[]', 'test')", (app_id, resume_id))
    conn.execute("INSERT INTO ai_log (prompt_version, model, input_chars) VALUES ('v1', 'm', 5)")
    conn.commit()


# ---------- export (AC24) ----------

def test_export_has_every_field_and_one_row_per_application(conn):
    add(conn, location="Kuala Lumpur", source="LinkedIn", link="https://example.com/job/1",
        job_text="SQL and Python", applied_date="2026-12-01", notes="Line 1\nLine 2")
    add(conn, company="Sampel Data Lab", status="Saved")
    rows = read_csv(export_applications_csv(conn))
    assert list(rows[0]) == list(APPLICATION_FIELDS)
    assert len(rows) == db.count_applications(conn) == 2
    assert rows[0]["notes"] == "Line 1\nLine 2"
    assert rows[0]["follow_up_date"] == "2026-12-08"
    assert rows[1]["applied_date"] == ""  # NULL is an empty cell


def test_history_export_has_one_row_per_history_row(conn):
    app_id = add(conn)
    change_status(conn, app_id, "Screening", TODAY)
    add(conn, company="Other")
    rows = read_csv(export_history_csv(conn))
    count = conn.execute("SELECT COUNT(*) FROM status_history").fetchone()[0]
    assert list(rows[0]) == list(HISTORY_FIELDS)
    assert len(rows) == count == 3
    assert rows[0]["from_status"] == "" and rows[1]["to_status"] == "Screening"


def test_formula_text_is_exported_inert(conn):
    add(conn, company='=HYPERLINK("http://x","y")', role="+SUM(1,2)", notes="@cmd",
        location="-2+3")
    row = read_csv(export_applications_csv(conn))[0]
    assert row["company"] == '\'=HYPERLINK("http://x","y")'
    assert row["role"] == "'+SUM(1,2)"
    assert row["notes"] == "'@cmd"
    assert row["location"] == "'-2+3"
    assert row["applied_date"] == TODAY.isoformat()  # dates are not touched


def test_export_of_empty_database_is_header_only(conn):
    assert read_csv(export_applications_csv(conn)) == []
    assert export_history_csv(conn).decode("utf-8-sig").strip() == ",".join(HISTORY_FIELDS)


# ---------- import (AC25) ----------

def test_export_then_import_into_empty_database_gives_the_same_applications(conn):
    add(conn, company='=HYPERLINK("http://x","y")', location="Petaling Jaya",
        source="Referral", link="https://example.com/a", job_text="- SQL\n- Power BI, \"Excel\"",
        applied_date="2026-11-20", follow_up_date="2026-11-30", notes="-5 days, ok")
    add(conn, company="Sampel Data Lab", role="Data Analyst", status="Saved")
    app_id = add(conn, company="Rekaan Health", role="BI Analyst")
    change_status(conn, app_id, "Interview", TODAY)
    exported = export_applications_csv(conn)

    empty = db.connect(":memory:")
    result = import_applications_csv(empty, "applications.csv", exported, TODAY)
    assert (result.rows_ok, result.rows_rejected) == (3, 0)
    assert all_applications(empty) == all_applications(conn)
    empty.close()


def test_template_imports_once_filled_in():
    assert template_csv().decode("utf-8-sig").strip() == HEADER
    conn = db.connect(":memory:")
    data = template_csv() + b"Contoh Pharma,Analyst,,,,,,Saved,,\r\n"
    assert import_applications_csv(conn, "t.csv", data, TODAY).rows_ok == 1


def test_each_bad_row_is_listed_with_its_row_number_and_one_reason(conn):
    data = make_csv(
        "Good Co,Analyst,,LinkedIn,,,2026-12-01,Applied,,",   # row 2: ok
        ",Analyst,,,,,,Saved,,",                                # row 3: missing company
        "Co,,,,,,,Saved,,",                                     # row 4: missing role
        "Co,Analyst,,,,,31/02/2026,Applied,,",                  # row 5: bad date
        "Co,Analyst,,,,,,Hired,,",                              # row 6: unknown status
        "Co,Analyst,,,ftp://x,,,Saved,,",                       # row 7: bad link
        "Co,Analyst,,,,,,,,",                                   # row 8: missing status
        "Co,Analyst,,Facebook,,,,Saved,,",                      # row 9: unknown source
        "Co,Analyst,,,,,,Saved",                                # row 10: too few values
        "Good Co 2,Analyst,,,,,05/12/2026,Applied,,",           # row 11: ok, day-first date
    )
    result = import_applications_csv(conn, "a.csv", data, TODAY)
    reasons = {row.row_number: row.reason for row in result.rejected}
    assert sorted(reasons) == [3, 4, 5, 6, 7, 8, 9, 10]
    assert "Company is required" in reasons[3]
    assert "Role is required" in reasons[4]
    assert "Applied date must be a real date" in reasons[5]
    assert "Unknown status 'Hired'" in reasons[6]
    assert "Link must start with" in reasons[7]
    assert "Status is required" in reasons[8]
    assert "Unknown source 'Facebook'" in reasons[9]
    assert "has 8 values" in reasons[10]
    assert result.rows_ok == 2
    assert result.rows_ok + result.rows_rejected == result.data_rows == 10
    assert db.count_applications(conn) == 2


def test_imported_rows_get_one_first_history_row(conn):
    data = make_csv("A,Analyst,,,,,2026-11-01,Interview,,", "B,Analyst,,,,,,Saved,,")
    result = import_applications_csv(conn, "a.csv", data, TODAY)
    first, second = (db.history_newest_first(conn, app_id) for app_id in result.new_ids)
    assert first == [{"id": 1, "from_status": None, "to_status": "Interview",
                      "changed_at": "2026-11-01"}]  # dated at the applied date
    assert second[0]["changed_at"] == TODAY.isoformat()  # no applied date: today
    assert len(second) == 1


def test_imported_row_is_stored_as_given_without_the_applied_date_rule(conn):
    result = import_applications_csv(conn, "a.csv", make_csv("A,Analyst,,,,,,Applied,,"), TODAY)
    saved = db.get_application(conn, result.new_ids[0])
    assert saved["applied_date"] is None and saved["follow_up_date"] is None


def test_duplicates_are_skipped_and_listed(conn):
    add(conn, company="Contoh Pharma", role="Analyst", applied_date="2026-12-01")
    data = make_csv(
        " contoh pharma ,ANALYST,,,,,01/12/2026,Applied,,",   # row 2: same as existing
        "New Co,Analyst,,,,,2026-12-01,Applied,,",           # row 3: ok
        "new co,analyst,,,,,2026-12-01,Screening,,",         # row 4: same as row 3
        "Contoh Pharma,Analyst,,,,,2026-12-02,Applied,,",    # row 5: other date, ok
    )
    result = import_applications_csv(conn, "a.csv", data, TODAY)
    assert [(row.row_number, row.reason) for row in result.duplicates] == [
        (2, DUPLICATE_REASON), (4, DUPLICATE_REASON)]
    assert result.rows_ok == 2 and result.rows_ok + result.rows_rejected == 4
    assert db.count_applications(conn) == 3


def test_header_names_are_trimmed_and_case_folded_and_unknown_columns_listed(conn):
    data = make_csv("A,Analyst,Saved,x", header=" Company ,ROLE,Status,Salary")
    result = import_applications_csv(conn, "a.csv", data, TODAY)
    assert result.rows_ok == 1
    assert result.ignored_columns == ["salary"]


def test_blank_lines_are_skipped_but_row_numbers_match_the_spreadsheet(conn):
    data = make_csv("A,Analyst,,,,,,Saved,,", "", ",Analyst,,,,,,Saved,,")
    result = import_applications_csv(conn, "a.csv", data, TODAY)
    assert result.data_rows == 2
    assert [row.row_number for row in result.rejected] == [4]


def test_windows_excel_encoding_is_read(conn):
    data = make_csv("Café Rekaan,Analyst,,,,,,Saved,,").decode().encode("cp1252")
    result = import_applications_csv(conn, "a.csv", data, TODAY)
    assert db.get_application(conn, result.new_ids[0])["company"] == "Café Rekaan"


@pytest.mark.parametrize("file_name, data, message", [
    ("a.csv", b"", "The file is empty"),
    ("a.csv", b"  \r\n\n", "The file is empty"),
    ("a.csv", HEADER.encode() + b"\n", "header row but no data rows"),
    ("a.xlsx", make_csv("A,B,,,,,,Saved,,"), "is not a .csv file"),
    ("a.txt", make_csv("A,B,,,,,,Saved,,"), "is not a .csv file"),
    ("photo.csv", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "binary data"),
    ("a.csv", b"name,age\nA,1\n", "missing these columns: company, role, status"),
    ("a.csv", b"\x81\x8d\x8f\x90", "unreadable characters"),
    ("a.csv", b"x" * (MAX_FILE_BYTES + 1), "over the 5 MB limit (5.01 MB)"),
    ("a.csv", b"company;role;status\nA;B;Saved\n", SEMICOLON_MESSAGE),
])
def test_bad_files_give_a_message_and_save_nothing(conn, file_name, data, message):
    with pytest.raises(InputError, match=re.escape(message)):
        import_applications_csv(conn, file_name, data, TODAY)
    assert db.count_applications(conn) == 0


def test_size_is_rounded_up_so_an_oversize_file_never_shows_as_5_00():
    assert size_text(MAX_FILE_BYTES) == "5.00 MB"
    assert size_text(MAX_FILE_BYTES + 1) == "5.01 MB"
    assert size_text(int(5.2 * 1024 * 1024)) == "5.20 MB"


def test_a_header_with_semicolons_and_commas_gets_the_missing_columns_message(conn):
    with pytest.raises(InputError, match="missing these columns: role, status"):
        import_applications_csv(conn, "a.csv", b"company,notes;x\nA,B\n", TODAY)


def test_a_file_of_exactly_5_mb_is_accepted(conn):
    data = make_csv("A,Analyst,,,,,,Saved,,")
    # Pad with blank lines of spaces (skipped on import) up to exactly 5 MB.
    padding = MAX_FILE_BYTES - len(data)
    data += (b" " * 999 + b"\n") * (padding // 1000) + b" " * (padding % 1000)
    assert len(data) == MAX_FILE_BYTES
    assert import_applications_csv(conn, "a.csv", data, TODAY).rows_ok == 1


# ---------- delete all (AC26) ----------

def test_delete_with_the_exact_word_empties_every_table(conn):
    fill_every_table(conn)
    assert all(count > 0 for count in table_counts(conn).values())
    delete_all_data(conn, "DELETE")
    assert set(table_counts(conn).values()) == {0}


@pytest.mark.parametrize("typed", ["", "delete", "Delete", " DELETE", "DELETE ", "yes", None])
def test_anything_else_deletes_nothing(conn, typed):
    fill_every_table(conn)
    before = table_counts(conn)
    message = "Nothing was deleted. Type exactly DELETE (capital letters, no spaces) to confirm."
    with pytest.raises(InputError, match=re.escape(message)):
        delete_all_data(conn, typed)
    assert table_counts(conn) == before
