"""Find skills from the dictionary (config/skills.yaml) in resume or job text.

Rules, in the order they are applied:
1. Text is read line by line, and each line sentence by sentence.
2. A skill name or synonym is found only as a whole word: the character just
   before and just after is not a letter, digit or underscore. A "+" or "#"
   just after also blocks a match, so "C" is not found in "C++" or "C#".
   After a name of 1-2 characters, "-" or "&" blocks it too ("C-suite", "R&D").
3. Matching ignores case, except for names of 1-2 characters (R, Go, C#, AI)
   and skills marked case_sensitive in the YAML (Excel, Spark).
4. Where two matches overlap, the longest wins ("SQL Server" over "SQL").
5. A skill directly after a negation phrase ("no experience in X", "without X",
   ...) or between "no" and "experience" ("no X experience") is negated. A list
   such as "without Python, R or SQL" negates every skill in the list.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_SKILLS_PATH = Path(__file__).resolve().parents[2] / "config" / "skills.yaml"

# A line longer than this is too long to show as evidence; show its sentence instead.
LONG_LINE_CHARS = 300

# Text between two skills that keeps them in one list: commas, slashes, brackets,
# "and", "or", "nor".
LIST_GAP = re.compile(r"^[\s,/&()]*(?:\b(?:and|or|nor)\b)?[\s,/&()]*$", re.IGNORECASE)

# Negation phrases that come before a skill (AC14), optionally followed by "any".
NEGATION_BEFORE = re.compile(
    r"\b(?:no\s+experience\s+(?:in|with)|without|not\s+familiar\s+with|never\s+used"
    r"|no\s+knowledge\s+of)(?:\s+any)?\s*$",
    re.IGNORECASE,
)
# "no X experience": "no" just before the skill and "experience" just after it.
NO_BEFORE = re.compile(r"\bno\s*$", re.IGNORECASE)
EXPERIENCE_AFTER = re.compile(r"^\s*experience\b", re.IGNORECASE)


class SkillsFileError(ValueError):
    """The skills YAML file is missing, empty or malformed. The message names the file."""


@dataclass(frozen=True)
class Skill:
    name: str
    patterns: tuple[re.Pattern, ...]


@dataclass(frozen=True)
class Mention:
    skill: str
    start: int
    end: int


@dataclass
class SkillReport:
    """Skills found in one text, each with the line it came from (the evidence)."""

    found: dict[str, str]  # skill name -> first line where it is found
    negated: dict[str, str]  # skill name -> line where it is negated; never also in found


def load_skills(path: str | Path = DEFAULT_SKILLS_PATH) -> list[Skill]:
    """Read and check the skills YAML file. Raise SkillsFileError on any problem."""
    path = Path(path)
    try:
        raw_text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise SkillsFileError(f"Cannot read the skills file {path}.") from error
    try:
        data = yaml.safe_load(raw_text)
    except yaml.YAMLError as error:
        raise SkillsFileError(f"The skills file {path} is not valid YAML: {error}") from error

    if not data:
        raise SkillsFileError(f"The skills file {path} is empty.")
    entries = data.get("skills") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not entries:
        raise SkillsFileError(f"The skills file {path} must contain a non-empty 'skills:' list.")

    skills = []
    seen_names = set()
    for number, entry in enumerate(entries, start=1):
        skill = parse_skill(entry, number, path)
        if skill.name.lower() in seen_names:
            raise SkillsFileError(f"The skills file {path} lists '{skill.name}' twice.")
        seen_names.add(skill.name.lower())
        skills.append(skill)
    return skills


def parse_skill(entry: object, number: int, path: Path) -> Skill:
    if not isinstance(entry, dict):
        raise SkillsFileError(f"The skills file {path}: entry {number} is not a name/synonyms block.")
    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        raise SkillsFileError(f"The skills file {path}: entry {number} needs a 'name'.")
    synonyms = entry.get("synonyms") or []
    if not isinstance(synonyms, list) or not all(
        isinstance(synonym, str) and synonym.strip() for synonym in synonyms
    ):
        raise SkillsFileError(
            f"The skills file {path}: 'synonyms' of '{name}' must be a list of text."
        )
    case_sensitive = entry.get("case_sensitive", False)
    if not isinstance(case_sensitive, bool):
        raise SkillsFileError(
            f"The skills file {path}: 'case_sensitive' of '{name}' must be true or false."
        )

    terms = [name.strip()] + [synonym.strip() for synonym in synonyms]
    patterns = tuple(term_pattern(term, case_sensitive) for term in terms)
    return Skill(name=name.strip(), patterns=patterns)


def term_pattern(term: str, case_sensitive: bool = False) -> re.Pattern:
    """Build the whole-word pattern for one skill name or synonym."""
    # Any run of spaces in the text matches a space in the term ("Power  BI").
    body = r"\s+".join(re.escape(word) for word in term.split())
    is_short = len(term) <= 2
    # After a short name a "-" or "&" also blocks a match: "C-suite", "Go-live", "R&D".
    blocked_after = r"[\w+#&-]" if is_short else r"[\w+#]"
    pattern = rf"(?<!\w){body}(?!{blocked_after})"
    if case_sensitive or is_short:
        return re.compile(pattern)
    return re.compile(pattern, re.IGNORECASE)


def detect_skills(text: str, skills: list[Skill]) -> SkillReport:
    """Find every dictionary skill in a resume or job text, with its source line."""
    found: dict[str, str] = {}
    negated: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            source = line if len(line) <= LONG_LINE_CHARS else sentence
            mentions = find_mentions(sentence, skills)
            negated_skills = find_negated(sentence, mentions)
            for mention in mentions:
                if mention.skill in negated_skills:
                    negated.setdefault(mention.skill, source)
                else:
                    found.setdefault(mention.skill, source)

    # A skill used positively anywhere counts as found, even if negated elsewhere.
    negated = {skill: line for skill, line in negated.items() if skill not in found}
    return SkillReport(found=found, negated=negated)


def find_mentions(sentence: str, skills: list[Skill]) -> list[Mention]:
    """Return the skill mentions in one sentence, left to right, without overlaps."""
    candidates = []
    for skill in skills:
        for pattern in skill.patterns:
            for match in pattern.finditer(sentence):
                candidates.append(Mention(skill.name, match.start(), match.end()))

    # Earliest first; at the same start, longest first. Then drop any match that
    # overlaps one already kept, so "SQL Server" is kept and "SQL" inside it dropped.
    candidates.sort(key=lambda mention: (mention.start, -(mention.end - mention.start)))
    mentions = []
    for candidate in candidates:
        if not mentions or candidate.start >= mentions[-1].end:
            mentions.append(candidate)
    return mentions


def find_negated(sentence: str, mentions: list[Mention]) -> set[str]:
    """Return the names of skills that a negation phrase applies to in this sentence."""
    negated = set()
    for group in group_lists(sentence, mentions):
        text_before = sentence[: group[0].start]
        text_after = sentence[group[-1].end :]
        if NEGATION_BEFORE.search(text_before) or (
            NO_BEFORE.search(text_before) and EXPERIENCE_AFTER.search(text_after)
        ):
            negated.update(mention.skill for mention in group)
    return negated


def group_lists(sentence: str, mentions: list[Mention]) -> list[list[Mention]]:
    """Group mentions that form one list, such as "Python, R or SQL"."""
    groups: list[list[Mention]] = []
    for mention in mentions:
        if groups and LIST_GAP.match(sentence[groups[-1][-1].end : mention.start]):
            groups[-1].append(mention)
        else:
            groups.append([mention])
    return groups
