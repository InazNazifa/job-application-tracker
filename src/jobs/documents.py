"""Read resume text from an uploaded PDF or DOCX file, or from pasted text.

Every check that can be done on the raw bytes (empty, size, extension, magic
bytes) runs before any parsing library sees the file. Every problem raises
DocumentError with a plain message that the app can show as it is.
"""

import io
from pathlib import Path

import docx
import pdfplumber
from pdfminer.pdfdocument import PDFEncryptionError
from pdfplumber.utils.exceptions import PdfminerException

MAX_FILE_BYTES = 5 * 1024 * 1024
MIN_PASTED_CHARS = 50
MAX_PASTED_CHARS = 100_000  # about 30 pages of text, far more than any resume

# The first bytes of each file type. A DOCX file is a zip archive.
MAGIC_BYTES = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04"}
# Word saves a password-protected .docx (and an old .doc) as an OLE container instead.
OLE_MAGIC_BYTES = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

SCANNED_PDF_MESSAGE = "No text found, this may be a scanned image. Paste the text instead."


class DocumentError(ValueError):
    """A resume file or pasted text that cannot be used. The message is for the user."""


def read_resume_file(filename: str, data: bytes) -> str:
    """Return the text of an uploaded .pdf or .docx resume, or raise DocumentError."""
    extension = check_file(filename, data)
    if extension == ".pdf":
        text = read_pdf_text(data)
    else:
        text = read_docx_text(data)
    return text


def check_file(filename: str, data: bytes) -> str:
    """Check an upload before parsing it. Return its extension (".pdf" or ".docx")."""
    if not isinstance(data, bytes):
        raise DocumentError("The upload could not be read as a file.")
    if len(data) == 0:
        raise DocumentError("The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise DocumentError("The file is larger than 5 MB. Upload a smaller file.")

    extension = Path(str(filename)).suffix.lower()
    if extension not in MAGIC_BYTES:
        raise DocumentError("Only .pdf and .docx files can be read.")
    if extension == ".docx" and data.startswith(OLE_MAGIC_BYTES):
        raise DocumentError(
            "This Word file is password-protected or in the old .doc format. "
            "Remove the password or save it as .docx, or paste the text instead."
        )
    if not data.startswith(MAGIC_BYTES[extension]):
        raise DocumentError(
            f"The file content does not match its {extension} extension. "
            "It may be a different type of file that was renamed."
        )
    return extension


def read_pdf_text(data: bytes) -> str:
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
    except PdfminerException as error:
        # pdfplumber wraps the original pdfminer error as its first argument.
        if error.args and isinstance(error.args[0], PDFEncryptionError):
            raise DocumentError(
                "This PDF is password-protected. Remove the password or paste the text instead."
            ) from error
        raise DocumentError("This PDF is damaged and cannot be read.") from error
    except Exception as error:
        # A damaged file can fail deep inside the parser with many error types;
        # the user only needs to know the file cannot be read.
        raise DocumentError("This PDF is damaged and cannot be read.") from error

    text = "\n".join(pages).strip()
    if not text:
        raise DocumentError(SCANNED_PDF_MESSAGE)
    return text


def read_docx_text(data: bytes) -> str:
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as error:
        # A damaged zip, or a zip that is not a Word document, fails here with
        # one of several error types; the user only needs to know it cannot be read.
        raise DocumentError("This Word file is damaged and cannot be read.") from error

    lines = [paragraph.text for paragraph in document.paragraphs]
    # Resumes often put sections in tables; read each cell as its own line.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                lines.append(cell.text)

    text = "\n".join(line for line in lines if line.strip()).strip()
    if not text:
        raise DocumentError("No text found in this Word file. Paste the text instead.")
    return text


def read_pasted_text(text: str) -> str:
    """Return pasted resume text, stripped, or raise DocumentError."""
    if not isinstance(text, str):
        raise DocumentError("The pasted resume must be text.")
    text = text.strip()
    if not text:
        raise DocumentError("Paste your resume text first.")
    if len(text) < MIN_PASTED_CHARS:
        raise DocumentError(
            f"The pasted text is too short (under {MIN_PASTED_CHARS} characters). "
            "Paste the whole resume."
        )
    if len(text) > MAX_PASTED_CHARS:
        raise DocumentError(
            f"The pasted text is longer than {MAX_PASTED_CHARS:,} characters. "
            "Paste only the resume."
        )
    return text
