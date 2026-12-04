"""Remove contact details and ID numbers from text before any AI request (AC32).

Each match is replaced by a placeholder: [LINK], [EMAIL], [ID], [PHONE] or [ADDRESS].
Personal names and employer names are NOT detected; this is a stated limit, and the reason
the user must check the redacted text before anything is sent (AC33).
"""

import re
from dataclasses import dataclass

# Rules run in this order. Links and emails go first, so the digits inside them are never
# read as a phone number; ID numbers go before phones, so a 12-digit IC is not a "phone".
RULES = [
    # A link runs to the next space, minus any full stop, comma or bracket at its end.
    ("LINK", re.compile(r"\b(?:https?://|www\.)[^\s<>\"']*[^\s<>\"'.,;:!?)\]]", re.IGNORECASE)),
    # A link without https:// or www., such as "linkedin.com/in/name": lower case, a common
    # ending and a path, so skill names like "Node.js/React" or "ASP.NET/C#" are kept.
    # Look-behinds like the one here start a match only where a run of the allowed
    # characters starts, so a long run is scanned once, not once per character.
    ("LINK", re.compile(r"(?<![a-z0-9.-])(?:[a-z0-9-]+\.)+"
                        r"(?:com|net|org|io|my|dev|me|co|uk|ai|app)"
                        r"/[^\s<>\"']*[^\s<>\"'.,;:!?)\]]")),
    ("EMAIL", re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+"
                         r"@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")),
    # Malaysian IC (NRIC): YYMMDD-PB-NNNN, or the same 12 digits written without dashes.
    ("ID", re.compile(r"\b\d{6}-\d{2}-\d{4}\b|\b\d{12}\b")),
    # Passport-like: 1-2 capital letters then 6-9 digits. "RM" is skipped so an amount
    # written without a space ("RM500000") is not taken for a passport number.
    ("ID", re.compile(r"\b(?!RM\d)[A-Z]{1,2}\d{6,9}\b")),
    # A phone starts with a country code (+60, (+60)) or a leading 0, then digit groups each
    # after at most one space, dot or dash. replace_phone keeps it unless it has 9+ digits,
    # so years, dates and amounts are left alone.
    ("PHONE", re.compile(r"(?<![\w+])(?:\(\+\d{1,3}\)|\+\d{1,3}|0)(?:[ .-]?(?:\(\d{1,4}\)|\d+))+")),
    # A house number before a street name is optional: "12, Jalan Contoh 3/1", "Lorong 5".
    # The address runs to the next comma or line end. The house number has at most four
    # parts ("12-3-1"), which also keeps a long run like "1-1-1-..." quick to scan.
    ("ADDRESS", re.compile(
        r"(?:\b(?:No\.?\s*)?\d+[A-Za-z]?(?:[-/]\d+){0,3},?\s+)?"
        r"\b(?i:jalan|jln|lorong|lrg|taman|tmn|persiaran|lebuh)\b[^,\n]*")),
    # Postcode and city: five digits, then one or more capitalised words ("47300 Petaling Jaya").
    ("ADDRESS", re.compile(r"\b\d{5}\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*")),
    # Street and number: "221B Baker Street", "1600 Main Road".
    ("ADDRESS", re.compile(
        r"\b\d+[A-Za-z]?\s+(?:[A-Z][A-Za-z]*\s+){1,3}"
        r"(?:Street|St|Road|Rd|Avenue|Ave|Lane|Drive|Close|Way|Boulevard)\b\.?")),
]

MIN_PHONE_DIGITS = 9  # the shortest Malaysian number with its area code, e.g. 07-123 4567


def replace_phone(match: re.Match) -> str:
    digits = sum(char.isdigit() for char in match.group())
    return "[PHONE]" if digits >= MIN_PHONE_DIGITS else match.group()


@dataclass
class Redaction:
    text: str
    counts: dict[str, int]  # how many of each kind were replaced, for the preview

    @property
    def total(self) -> int:
        return sum(self.counts.values())


def redact(text: str) -> Redaction:
    """Return the text with every listed kind replaced by its placeholder, and the counts."""
    counts = {"EMAIL": 0, "PHONE": 0, "ADDRESS": 0, "ID": 0, "LINK": 0}
    for kind, pattern in RULES:
        placeholder = f"[{kind}]"
        before = text.count(placeholder)
        text = pattern.sub(replace_phone if kind == "PHONE" else placeholder, text)
        # Counting placeholders, not matches, so a phone-like match that was kept is not
        # counted, and a placeholder already in the text is not counted again.
        counts[kind] += text.count(placeholder) - before
    return Redaction(text, counts)
