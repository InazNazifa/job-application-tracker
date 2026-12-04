"""AC10 (resume save), AC15-AC17: match report, rough text overlap and edge messages."""

import json
import time
from datetime import date

import pytest

from jobs import applications as apps
from jobs import matching
from jobs.errors import InputError
from jobs.resumes import list_resumes, save_resume
from jobs.similarity import text_overlap
from jobs.skills import load_skills

TODAY = date(2026, 12, 5)

JOB_TEXT = """Data Analyst, finance team
You will build Power BI dashboards and write SQL every day.
Python is a plus. Experience with Tableau is welcome.
No SAS experience needed."""

RESUME_TEXT = """Made-up Person, analyst
Built Power BI reports for the purchase-to-pay team.
Wrote SQL queries against the general ledger.
No experience in Tableau."""


@pytest.fixture(scope="module")
def skills():
    return load_skills()


def add_application(conn, job_text):
    form = apps.ApplicationForm(company="Example Co", role="Analyst", job_text=job_text)
    return apps.add_application(conn, form, "Saved", TODAY)


# ---------- saving resumes (AC10, save part) ----------

def test_resume_is_saved_and_listed(conn):
    resume_id = save_resume(conn, "  Analyst v1 ", RESUME_TEXT)
    [saved] = list_resumes(conn)
    assert (saved["id"], saved["version_name"]) == (resume_id, "Analyst v1")


def test_duplicate_version_name_is_refused_and_nothing_is_saved(conn):
    save_resume(conn, "Analyst v1", RESUME_TEXT)
    with pytest.raises(InputError, match="already exists"):
        save_resume(conn, " Analyst v1", "A different resume text that should not be saved.")
    assert len(list_resumes(conn)) == 1


@pytest.mark.parametrize(("name", "text", "message"), [
    ("", RESUME_TEXT, "version name"),
    ("   ", RESUME_TEXT, "version name"),
    (None, RESUME_TEXT, "version name"),
    ("x" * 101, RESUME_TEXT, "longer than 100"),
    ("v1", "", "no text"),
    ("v1", 42, "no text"),
])
def test_bad_resume_input_is_refused(conn, name, text, message):
    with pytest.raises(InputError, match=message):
        save_resume(conn, name, text)
    assert list_resumes(conn) == []


# ---------- rough text overlap (AC16) ----------

def test_identical_texts_give_100_percent():
    assert round(text_overlap(JOB_TEXT, JOB_TEXT) * 100) == 100


def test_unrelated_texts_give_under_20_percent():
    cooking = "Whisk the eggs with sugar, fold in flour and bake the sponge for forty minutes."
    assert text_overlap(JOB_TEXT, cooking) < 0.20


def test_texts_with_only_common_words_give_0():
    assert text_overlap("the and of", "is it the") == 0.0


def test_caption_is_the_fixed_text():
    assert matching.OVERLAP_CAPTION == (
        "This is not a hiring score and says nothing about your chances."
    )


# ---------- match report (AC15) ----------

def test_matched_and_missing_skills_come_with_their_lines(skills):
    report = matching.compare(JOB_TEXT, RESUME_TEXT, skills)

    matched = {item.skill: (item.resume_line, item.job_line) for item in report.matched}
    assert matched == {
        "Power BI": ("Built Power BI reports for the purchase-to-pay team.",
                     "You will build Power BI dashboards and write SQL every day."),
        "SQL": ("Wrote SQL queries against the general ledger.",
                "You will build Power BI dashboards and write SQL every day."),
    }
    missing = {item.skill: item.job_line for item in report.missing}
    assert missing == {
        "Python": "Python is a plus. Experience with Tableau is welcome.",
        "Tableau": "Python is a plus. Experience with Tableau is welcome.",
    }
    # SAS is negated in the job text, so it is not required at all.
    assert "SAS" not in matched and "SAS" not in missing
    assert report.message is None


def test_negated_resume_skill_is_shown_separately_and_not_matched(skills):
    report = matching.compare(JOB_TEXT, RESUME_TEXT, skills)
    assert [(item.skill, item.resume_line) for item in report.negated] == [
        ("Tableau", "No experience in Tableau.")
    ]
    assert "Tableau" not in [item.skill for item in report.matched]


def test_skills_are_listed_in_the_order_the_job_asks_for_them(skills):
    report = matching.compare(JOB_TEXT, RESUME_TEXT, skills)
    assert [item.skill for item in report.matched] == ["Power BI", "SQL"]
    assert [item.skill for item in report.missing] == ["Python", "Tableau"]


def test_overlap_label_shows_a_whole_percentage(skills):
    report = matching.compare(JOB_TEXT, JOB_TEXT, skills)
    assert report.overlap_label == "Rough text overlap: 100%"


def test_result_is_saved_with_the_method_version(conn, skills):
    app_id = add_application(conn, JOB_TEXT)
    resume_id = save_resume(conn, "v1", RESUME_TEXT)

    report = matching.run_match(conn, app_id, resume_id, skills)

    row = conn.execute("SELECT * FROM match_results").fetchone()
    assert (row["application_id"], row["resume_id"]) == (app_id, resume_id)
    assert json.loads(row["matched"]) == ["Power BI", "SQL"]
    assert json.loads(row["missing"]) == ["Python", "Tableau"]
    assert row["similarity"] == pytest.approx(report.similarity)
    assert row["method_version"] == matching.METHOD_VERSION


# ---------- edge cases (AC17) ----------

def test_job_text_with_no_dictionary_skill_gives_a_message_and_no_percentage(conn, skills):
    app_id = add_application(conn, "We need a friendly person to answer the phone.")
    resume_id = save_resume(conn, "v1", RESUME_TEXT)

    report = matching.run_match(conn, app_id, resume_id, skills)

    assert report.message == "No skills from the dictionary were found in this job text"
    assert report.similarity is None and report.overlap_label is None
    assert report.matched == [] and report.missing == []
    assert conn.execute("SELECT COUNT(*) FROM match_results").fetchone()[0] == 0


def test_resume_with_no_dictionary_skill_shows_every_required_skill_as_missing(skills):
    resume = "I enjoy gardening and long walks, and I am always on time for my shifts."
    report = matching.compare(JOB_TEXT, resume, skills)
    assert report.matched == []
    assert [item.skill for item in report.missing] == ["Power BI", "SQL", "Python", "Tableau"]
    assert report.message == matching.NO_RESUME_SKILLS_MESSAGE
    assert report.similarity is not None


@pytest.mark.parametrize("job_text", ["", "   \n  "])
def test_application_with_no_job_text_asks_for_it(conn, skills, job_text):
    app_id = add_application(conn, job_text)
    resume_id = save_resume(conn, "v1", RESUME_TEXT)
    with pytest.raises(InputError, match="no job description"):
        matching.run_match(conn, app_id, resume_id, skills)


def test_no_saved_resume_asks_for_one(conn, skills):
    app_id = add_application(conn, JOB_TEXT)
    with pytest.raises(InputError, match="Add a resume first"):
        matching.run_match(conn, app_id, None, skills)


@pytest.mark.parametrize(("job_text", "resume_text"), [(None, RESUME_TEXT), (JOB_TEXT, 7)])
def test_text_of_the_wrong_type_gives_a_message(skills, job_text, resume_text):
    with pytest.raises(InputError):
        matching.compare(job_text, resume_text, skills)


# ---------- speed (AC15, NFR1) ----------

def test_three_page_resume_against_2000_word_posting_is_under_5_seconds(conn, skills):
    # About 3 pages: 150 lines, roughly 1,500 words, with skills spread through it.
    resume_lines = [
        f"Line {n}: built Power BI and Excel reports, wrote SQL and Python for the "
        f"finance team, reconciled the general ledger at month-end close."
        for n in range(150)
    ]
    # Over 2,000 words: 200 sentences of 11 words, about 15,600 characters.
    job_sentences = [
        f"Role {n} needs Tableau, SQL, Python and stakeholder management skills daily."
        for n in range(200)
    ]
    job_text = " ".join(job_sentences)
    assert len(job_text.split()) >= 2_000
    app_id = add_application(conn, job_text)
    resume_id = save_resume(conn, "long", "\n".join(resume_lines))

    start = time.perf_counter()
    report = matching.run_match(conn, app_id, resume_id, skills)
    seconds = time.perf_counter() - start

    print(f"match of 3-page resume vs 2,000-word posting: {seconds:.3f} s")
    assert report.matched
    assert seconds < 5.0
