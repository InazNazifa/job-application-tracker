"""Tests for the skill dictionary and matching (AC12, AC13, AC14, AC18)."""

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from jobs.skills import DEFAULT_SKILLS_PATH, SkillsFileError, detect_skills, load_skills

ROOT = Path(__file__).resolve().parents[1]
SKILLS = load_skills()


def found(text: str) -> set[str]:
    return set(detect_skills(text, SKILLS).found)


def negated(text: str) -> set[str]:
    return set(detect_skills(text, SKILLS).negated)


# AC12: the shipped dictionary.

def test_shipped_dictionary_has_at_least_60_skills():
    assert len(SKILLS) >= 60


def test_shipped_dictionary_covers_the_required_groups():
    names = {skill.name for skill in SKILLS}
    required = {
        "Python", "R", "SQL", "Go", "C", "C++", "C#",  # languages
        "Power BI", "Excel", "Tableau", "pandas", "scikit-learn",  # data tools
        "AWS", "Azure",  # cloud
        "Purchase-to-pay", "Accounts payable", "Invoice matching", "SAP",  # finance / P2P
        "Communication", "Stakeholder management",  # soft skills
    }
    assert required <= names


@pytest.mark.parametrize("spelling", ["Power BI", "PowerBI", "Power-BI", "power bi"])
def test_synonyms_resolve_to_the_canonical_name(spelling):
    assert found(f"Built reports in {spelling} every week.") == {"Power BI"}


def test_finance_synonyms_resolve():
    text = "Ran procure-to-pay in SAP S/4HANA with three-way matching."
    assert found(text) == {"Purchase-to-pay", "SAP", "Invoice matching"}


def test_adding_a_skill_needs_only_a_yaml_edit(tmp_path):
    path = tmp_path / "skills.yaml"
    path.write_text("skills:\n  - name: Kedro\n    synonyms: [kedro pipelines]\n", encoding="utf-8")
    skills = load_skills(path)
    assert set(detect_skills("Built kedro pipelines for the team.", skills).found) == {"Kedro"}


# AC12: a bad YAML file gives a clear message naming the file.

@pytest.mark.parametrize(
    "content, expected_words",
    [
        ("", "is empty"),
        ("# only a comment\n", "is empty"),
        ("skills: [unclosed\n", "not valid YAML"),
        ("skills:\n  - name: Python\n   synonyms: [bad indent]\n", "not valid YAML"),
        ("other: 1\n", "'skills:' list"),
        ("skills: []\n", "'skills:' list"),
        ("- Python\n- SQL\n", "'skills:' list"),
        ("skills:\n  - Python\n", "entry 1 is not"),
        ("skills:\n  - synonyms: [Py]\n", "entry 1 needs a 'name'"),
        ("skills:\n  - name: Python\n    synonyms: Py\n", "must be a list"),
        ("skills:\n  - name: Python\n    synonyms: [1, 2]\n", "must be a list"),
        ("skills:\n  - name: Excel\n    case_sensitive: maybe\n", "true or false"),
        ("skills:\n  - name: SQL\n  - name: sql\n", "twice"),
    ],
)
def test_bad_skills_file_gives_a_message_naming_the_file(tmp_path, content, expected_words):
    path = tmp_path / "my_skills.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(SkillsFileError) as error:
        load_skills(path)
    assert "my_skills.yaml" in str(error.value)
    assert expected_words in str(error.value)


def test_missing_skills_file_gives_a_message_naming_the_file(tmp_path):
    with pytest.raises(SkillsFileError, match="missing.yaml"):
        load_skills(tmp_path / "missing.yaml")


def test_default_path_points_at_the_shipped_file():
    assert DEFAULT_SKILLS_PATH == ROOT / "config" / "skills.yaml"


# AC13: whole-word, case and short-name rules. Each case has a pass and a fail.

@pytest.mark.parametrize(
    "text, skill, expected",
    [
        ("Analysis in R and Python.", "R", True),
        ("Rewrote the service in Rust.", "R", False),
        ("Our R&D team.", "R", False),
        ("Backend services in Go.", "Go", True),
        ("Used Google Sheets and Django.", "Go", False),
        ("Please go ahead and apply.", "Go", False),
        ("Supported the Go-live of the new system.", "Go", False),
        ("Firmware written in C.", "C", True),
        ("A crescent-shaped logo.", "C", False),
        ("Reported to the C-suite.", "C", False),
        ("Wrote C++ libraries.", "C", False),
        ("Wrote C++ libraries.", "C++", True),
        ("Desktop tools in C#.", "C", False),
        ("Desktop tools in C#.", "C#", True),
        ("desktop tools in c#.", "C#", False),
        ("Built SQL reports.", "SQL", True),
        ("built sql reports.", "SQL", True),
        ("Ran MySQL databases.", "SQL", False),
        ("Strong Excel skills.", "Excel", True),
        ("I excel at teamwork.", "Excel", False),
        ("Exposure to AI tools.", "Artificial intelligence", True),
        ("Our aim is quality.", "Artificial intelligence", False),
    ],
)
def test_whole_word_and_case_rules(text, skill, expected):
    assert (skill in found(text)) is expected


def test_longest_overlapping_match_wins():
    assert found("Maintained SQL Server databases.") == {"SQL Server"}
    assert found("Rolled out SAP Ariba.") == {"Ariba"}


def test_each_skill_comes_with_its_source_line():
    text = "Alex Example\nTools: Python, Tableau\n\nLed month-end close for two entities."
    report = detect_skills(text, SKILLS)
    assert report.found == {
        "Python": "Tools: Python, Tableau",
        "Tableau": "Tools: Python, Tableau",
        "Month-end close": "Led month-end close for two entities.",
    }


def test_a_very_long_line_gives_its_sentence_as_the_source():
    filler = "Worked on many reporting projects for the business. " * 8
    line = filler + "Built forecasts in Python."
    report = detect_skills(line, SKILLS)
    assert report.found["Python"] == "Built forecasts in Python."


def test_text_with_no_dictionary_skill_finds_nothing():
    report = detect_skills("I like walking and cooking.", SKILLS)
    assert report.found == {} and report.negated == {}


# AC14: negation, in resume text and in job text, within one sentence.

@pytest.mark.parametrize(
    "text, expected_negated",
    [
        # resume text
        ("No experience in Tableau.", {"Tableau"}),
        ("No experience with Snowflake yet.", {"Snowflake"}),
        ("I have no Docker experience.", {"Docker"}),
        ("Reports were built without VBA.", {"VBA"}),
        ("Built it without any Python.", {"Python"}),
        ("Not familiar with Azure or AWS.", {"Azure", "AWS"}),
        ("Never used SPSS, SAS or R.", {"SPSS", "SAS", "R"}),
        ("No knowledge of SAP.", {"SAP"}),
        # job text
        ("No SQL experience needed.", {"SQL"}),
        ("No knowledge of Python is required.", {"Python"}),
        ("You can start without Power BI experience.", {"Power BI"}),
    ],
)
def test_negated_skills_are_not_counted(text, expected_negated):
    report = detect_skills(text, SKILLS)
    assert set(report.negated) == expected_negated
    assert not expected_negated & set(report.found)
    for line in report.negated.values():
        assert line == text


def test_negation_stops_at_a_new_clause():
    text = "No experience in Tableau, but I use Power BI daily."
    assert negated(text) == {"Tableau"}
    assert found(text) == {"Power BI"}


def test_negation_does_not_reach_the_next_sentence():
    text = "No experience in Tableau. Python and SQL every day."
    assert negated(text) == {"Tableau"}
    assert found(text) == {"Python", "SQL"}


def test_skill_used_positively_elsewhere_counts_as_found():
    text = "No experience in Tableau.\nBuilt Tableau dashboards for sales."
    report = detect_skills(text, SKILLS)
    assert report.found == {"Tableau": "Built Tableau dashboards for sales."}
    assert report.negated == {}


# AC18: the labelled set and the evaluation script.

def test_labelled_set_meets_the_size_rules():
    labelled = yaml.safe_load((ROOT / "evals" / "skills_labelled.yaml").read_text("utf-8"))
    passages = labelled["dev"] + labelled["holdout"]
    distinct = set()
    for passage in passages:
        distinct.update(passage.get("skills") or [])
        distinct.update(passage.get("negated") or [])
    assert len(passages) >= 40
    assert labelled["dev"] and labelled["holdout"]
    assert len(distinct) >= 30
    assert sum("short-name" in (passage.get("tags") or []) for passage in passages) >= 8
    assert sum(bool(passage.get("negated")) for passage in passages) >= 6


def test_evaluation_script_reports_precision_and_recall_for_both_splits():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "evaluate_skills.py")],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert any("Precision" in line and "Recall" in line for line in lines)
    for split in ("dev", "holdout"):
        row = next(line for line in lines if line.startswith(split + " "))
        assert row.count("%") == 2
        assert f"Misses in {split}:" in result.stdout
