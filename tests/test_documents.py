"""Tests for reading resume text (AC10 extraction part, AC11).

All test files are small made-up documents built here, so no binary files are
committed and nothing depends on a real resume.
"""

import io
import zipfile

import docx
import pytest

from jobs.documents import (
    MAX_FILE_BYTES,
    SCANNED_PDF_MESSAGE,
    DocumentError,
    read_pasted_text,
    read_resume_file,
)

KNOWN_SENTENCE = "Built monthly dashboards in Power BI for the finance team."


def make_pdf(lines: list[str], password_protected: bool = False) -> bytes:
    """Build a one-page PDF by hand. With no lines the page has only a drawn line
    and no text layer, like a scanned image."""
    if lines:
        operations = ["BT /F1 12 Tf 72 720 Td 16 TL"]
        operations += [f"({line}) Tj T*" for line in lines]
        operations.append("ET")
    else:
        operations = ["0 0 m 200 200 l S"]
    content = "\n".join(operations).encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        ),
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    trailer_extra = b""
    if password_protected:
        # A standard security entry whose user-password check fails for an
        # empty password, so a reader must ask for the password.
        objects.append(
            b"<< /Filter /Standard /V 1 /R 2 /O <" + b"11" * 32 + b"> /U <"
            + b"22" * 32 + b"> /P -4 >>"
        )
        trailer_extra = b" /Encrypt 6 0 R /ID [<" + b"33" * 16 + b"> <" + b"33" * 16 + b">]"

    pdf = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_start = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R" % (len(objects) + 1) + trailer_extra
    pdf += b" >>\nstartxref\n%d\n%%%%EOF\n" % xref_start
    return pdf


def make_docx(paragraphs: list[str], table_cells: list[str] | None = None) -> bytes:
    document = docx.Document()
    for text in paragraphs:
        document.add_paragraph(text)
    if table_cells:
        table = document.add_table(rows=1, cols=len(table_cells))
        for cell, text in zip(table.rows[0].cells, table_cells):
            cell.text = text
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def assert_refused(filename: str, data: bytes, expected_words: str) -> None:
    with pytest.raises(DocumentError) as error:
        read_resume_file(filename, data)
    assert expected_words in str(error.value)


# AC10: each input type extracts the known sentence.

def test_pdf_text_is_extracted():
    text = read_resume_file("resume.pdf", make_pdf(["Alex Example", KNOWN_SENTENCE]))
    assert KNOWN_SENTENCE in text
    assert text.splitlines()[0] == "Alex Example"


def test_docx_text_is_extracted_including_tables():
    data = make_docx(["Alex Example", KNOWN_SENTENCE], table_cells=["Skills", "SQL, Excel"])
    text = read_resume_file("Resume.DOCX", data)
    assert KNOWN_SENTENCE in text
    assert "SQL, Excel" in text.splitlines()


def test_pasted_text_is_returned_stripped():
    pasted = f"\n  Alex Example\n{KNOWN_SENTENCE}\n  "
    assert read_pasted_text(pasted) == f"Alex Example\n{KNOWN_SENTENCE}"


# AC11: file problems give a plain message.

def test_empty_file_is_refused():
    assert_refused("resume.pdf", b"", "empty")


def test_file_over_5_mb_is_refused_before_parsing():
    # Valid PDF start, then padding: refused on size alone.
    data = b"%PDF-1.4\n" + b"0" * MAX_FILE_BYTES
    assert_refused("resume.pdf", data, "larger than 5 MB")


def test_file_of_exactly_5_mb_passes_the_size_check():
    data = make_pdf([KNOWN_SENTENCE])
    data += b"\n%" + b"0" * (MAX_FILE_BYTES - len(data) - 2)
    assert len(data) == MAX_FILE_BYTES
    assert KNOWN_SENTENCE in read_resume_file("resume.pdf", data)


@pytest.mark.parametrize("filename", ["resume.txt", "resume.doc", "resume.exe", "resume", ""])
def test_other_extensions_are_refused(filename):
    assert_refused(filename, make_pdf([KNOWN_SENTENCE]), "Only .pdf and .docx")


def test_renamed_executable_is_refused():
    fake_exe = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 200
    assert_refused("resume.pdf", fake_exe, "does not match its .pdf extension")
    assert_refused("resume.docx", fake_exe, "does not match its .docx extension")


def test_pdf_renamed_as_docx_is_refused():
    assert_refused("resume.docx", make_pdf([KNOWN_SENTENCE]), "does not match")


def test_corrupt_pdf_is_refused():
    assert_refused("resume.pdf", b"%PDF-1.4\nthis is not really a pdf", "damaged")


def test_truncated_pdf_is_refused():
    data = make_pdf([KNOWN_SENTENCE])
    assert_refused("resume.pdf", data[: len(data) // 3], "damaged")


def test_corrupt_docx_is_refused():
    assert_refused("resume.docx", b"PK\x03\x04" + b"not a real zip" * 10, "damaged")


def test_zip_that_is_not_a_word_file_is_refused():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("notes.txt", "hello")
    assert_refused("resume.docx", buffer.getvalue(), "damaged")


def test_password_protected_pdf_is_refused():
    data = make_pdf([KNOWN_SENTENCE], password_protected=True)
    assert_refused("resume.pdf", data, "password-protected")


def test_password_protected_docx_is_refused():
    # Word stores a password-protected .docx as an OLE container, not a zip.
    ole_file = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 500
    assert_refused("resume.docx", ole_file, "password-protected")


def test_scanned_pdf_with_no_text_layer_gives_the_exact_message():
    with pytest.raises(DocumentError) as error:
        read_resume_file("scan.pdf", make_pdf([]))
    assert str(error.value) == SCANNED_PDF_MESSAGE
    assert SCANNED_PDF_MESSAGE == (
        "No text found, this may be a scanned image. Paste the text instead."
    )


def test_docx_with_no_text_is_refused():
    assert_refused("resume.docx", make_docx(["", "   "]), "No text found")


def test_upload_that_is_not_bytes_is_refused():
    assert_refused("resume.pdf", "not bytes", "could not be read")


@pytest.mark.parametrize("pasted", ["", "   \n\t  "])
def test_empty_pasted_text_is_refused(pasted):
    with pytest.raises(DocumentError, match="Paste your resume text first"):
        read_pasted_text(pasted)


def test_pasted_text_under_50_characters_is_refused():
    with pytest.raises(DocumentError, match="too short"):
        read_pasted_text("x" * 49)
    assert read_pasted_text("x" * 50) == "x" * 50


def test_very_long_pasted_text_is_refused():
    with pytest.raises(DocumentError, match="longer than"):
        read_pasted_text("word " * 30_000)


def test_pasted_text_that_is_not_a_string_is_refused():
    with pytest.raises(DocumentError, match="must be text"):
        read_pasted_text(None)
