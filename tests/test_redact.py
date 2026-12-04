"""AC32: contact details and ID numbers are replaced; ordinary numbers are kept."""

import time

import pytest

from jobs.demo import RESUME_FILE
from jobs.redact import redact

EMAILS = ["aina.sampel@example.com", "AINA+jobs@mail.example.co.uk", "a_s-1@sub.example.my"]
PHONES = ["+60 12-345 6789", "012-3456789", "(+60) 12 3456789", "03-1234 5678",
          "+44 20 7946 0958", "+1 (415) 555-0132", "+60123456789", "012.345.6789",
          "07-123 4567"]
IC_NUMBERS = ["990101-00-1234", "990101001234"]
PASSPORTS = ["A12345678", "K1234567", "AB123456789"]
LINKS = ["https://example.com/jobs/101", "http://example.com", "www.example.com/aina",
         "linkedin.com/in/aina-sampel", "github.com/aina-sampel"]
ADDRESSES = ["12, Jalan Contoh 3/1", "No. 5 Lorong Sampel 2", "Lrg Rekaan 7", "Taman Sampel Jaya",
             "47300 Petaling Jaya", "221B Baker Street", "1600 Main Road"]
ORDINARY = [
    "Graduated in 2021.",
    "3 years of experience with SQL.",
    "Approved payments of up to RM 5,000 each.",
    "Budget of RM500000 a year.",
    "Worked there from 2019-2021.",
    "Started on 2026-12-05, left on 05/12/2027.",
    "Cut manual checks by 30% for 5 team leads.",
    "Processed about 400 supplier invoices a month.",
    "Built dashboards in Q3 2021 using Node.js/React and ASP.NET/C#.",
    "Rated 4.5 out of 5; ISO 27001 and ISO27001 audits; certificate PL-300.",
    "Period 01-01-2021 to 31-12-2021.",
]


@pytest.mark.parametrize("email", EMAILS)
def test_emails_are_removed(email):
    result = redact(f"Email: {email}, thanks")
    assert result.text == "Email: [EMAIL], thanks"
    assert result.counts["EMAIL"] == 1


@pytest.mark.parametrize("phone", PHONES)
def test_phones_are_removed(phone):
    result = redact(f"Call {phone} today")
    assert result.text == "Call [PHONE] today"
    assert result.counts["PHONE"] == 1


@pytest.mark.parametrize("number", IC_NUMBERS + PASSPORTS)
def test_ic_and_passport_like_numbers_are_removed(number):
    result = redact(f"ID: {number}.")
    assert result.text == "ID: [ID]."
    assert result.counts["ID"] == 1


@pytest.mark.parametrize("link", LINKS)
def test_links_are_removed_without_the_full_stop_after_them(link):
    result = redact(f"See {link}.")
    assert result.text == "See [LINK]."
    assert result.counts["LINK"] == 1


@pytest.mark.parametrize("address", ADDRESSES)
def test_address_lines_are_removed(address):
    result = redact(f"Lives at {address}, Malaysia")
    assert result.text == "Lives at [ADDRESS], Malaysia"
    assert result.counts["ADDRESS"] == 1


@pytest.mark.parametrize("text", ORDINARY)
def test_ordinary_numbers_and_skill_names_are_kept(text):
    result = redact(text)
    assert result.text == text
    assert result.total == 0


def test_full_address_line_and_counts_per_kind():
    text = ("Address: 12, Jalan Contoh 3/1, Taman Sampel, 47300 Petaling Jaya, Selangor\n"
            "Email aina.sampel@example.com or call +60 12-000 0123 or 03-1234 5678\n"
            "Profile https://example.com/aina-sampel")
    result = redact(text)
    assert result.text == ("Address: [ADDRESS], [ADDRESS], [ADDRESS], Selangor\n"
                           "Email [EMAIL] or call [PHONE] or [PHONE]\n"
                           "Profile [LINK]")
    assert result.counts == {"EMAIL": 1, "PHONE": 2, "ADDRESS": 3, "ID": 0, "LINK": 1}
    assert result.total == 7


def test_a_placeholder_already_in_the_text_is_not_counted():
    result = redact("Write to [EMAIL] or aina@example.com")
    assert result.text == "Write to [EMAIL] or [EMAIL]"
    assert result.counts["EMAIL"] == 1


def test_sample_resume_keeps_skills_and_loses_every_contact_detail():
    original = RESUME_FILE.read_text(encoding="utf-8")
    result = redact(original)
    for detail in ("aina.sampel@example.com", "12-000 0123", "990101-00-1234", "Jalan Contoh",
                   "Taman Sampel", "47300", "https://example.com/aina-sampel"):
        assert detail in original and detail not in result.text
    for kept in ("SQL", "Power BI", "3 years", "RM 5,000", "2021 to 2023", "30%",
                 "AINA SAMPEL", "Contoh Shared Services"):  # names are a stated limit
        assert kept in result.text
    assert result.counts == {"EMAIL": 1, "PHONE": 1, "ADDRESS": 3, "ID": 1, "LINK": 1}


def test_empty_text():
    result = redact("")
    assert result.text == "" and result.total == 0


@pytest.mark.parametrize("piece", ["1-", "a.", "a@", "12, ", "0 ", "x@y.", "1 Aa "])
def test_long_repetitive_text_is_quick(piece):
    """Guards against patterns that slow down badly on long input (20,000-character job text
    is allowed). "1-" and "a." took over 10 seconds before the look-behinds and the
    house-number limit were added."""
    start = time.perf_counter()
    redact(piece * 20_000)
    assert time.perf_counter() - start < 2
