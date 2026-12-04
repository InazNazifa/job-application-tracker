"""Smoke tests of the screens with Streamlit's AppTest, in demo mode (made-up sample data).

The logic behind each screen is tested in the other files; these check that every page
renders, the sidebar count is there, and the main buttons work end to end.
"""

import io
from pathlib import Path

import docx
import pytest
from streamlit.testing.v1 import AppTest

from jobs import db
from jobs.applications import EMPTY_DEMO_MESSAGE, EMPTY_MESSAGE
from jobs.csv_io import DATES_HINT
from jobs.matching import NO_JOB_TEXT_MESSAGE, OVERLAP_CAPTION
from jobs.reports import NO_APPLICATIONS_MESSAGE

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PAGES = ["Applications", "Follow-ups", "Match", "Dashboard", "Settings"]
DEMO_NOTICE = "Use sample files only. This demo shares a public server."


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    # Generous timeout: the first run in a process imports scikit-learn (several seconds).
    at = AppTest.from_file(APP, default_timeout=90)
    at.run()
    assert not at.exception, at.exception
    return at


def go_to(at: AppTest, page: str) -> AppTest:
    at.sidebar.radio[0].set_value(page).run()
    assert not at.exception, at.exception
    return at


def click(at: AppTest, label: str) -> AppTest:
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, at.exception
    return at


def all_text(at: AppTest) -> str:
    parts = [e.value for kind in ("markdown", "caption", "info", "warning", "error", "success",
                                  "text")
             for e in getattr(at, kind)]
    parts += [f"{m.label} {m.value}" for m in at.metric]
    return "\n".join(str(p) for p in parts)


def sidebar_text(at: AppTest) -> str:
    return "\n".join(m.value for m in at.sidebar.markdown)


def text_input(at: AppTest, label: str):
    return next(t for t in at.text_input if t.label == label)


@pytest.mark.parametrize("page", PAGES)
def test_every_page_renders_in_demo_mode_with_the_overdue_count(app, page):  # AC9
    go_to(app, page)
    assert app.header[0].value == page
    # The sample always has 4 overdue follow-ups, whatever today is (data/sample/README.md).
    assert "4 overdue" in sidebar_text(app)


@pytest.mark.parametrize("page", ["Match", "Settings"])
def test_upload_pages_show_the_demo_notice(app, page):  # AC27
    go_to(app, page)
    assert DEMO_NOTICE in all_text(app)


def test_quick_path_add_stores_risky_text_exactly_and_shows_it_as_plain_text(app):  # AC1-AC3
    risky = "<script>alert(1)</script>"
    text_input(app, "Company (required)").set_value(risky)
    text_input(app, "Role (required)").set_value("x'); DROP TABLE applications;--")
    click(app, "Save application")
    assert "Saved application #19." in all_text(app)
    table = app.dataframe[0].value
    assert table["Company"].iloc[0] == risky  # newest first
    assert db.count_applications(app.session_state.conn) == 19


def test_add_without_company_names_the_field_and_saves_nothing(app):  # AC1
    text_input(app, "Role (required)").set_value("Analyst")
    click(app, "Save application")
    assert "Company is required." in [e.value for e in app.error]
    assert db.count_applications(app.session_state.conn) == 18


def test_filters_and_search(app):  # AC3
    app.selectbox(key="filter_source").set_value("Agency").run()
    assert len(app.dataframe[0].value) == 1
    app.text_input(key="filter_search").set_value("no such company").run()
    assert "No applications match" in [i.value for i in app.info]


def test_status_change_offers_allowed_moves_and_adds_history(app):  # AC4, AC5
    app.selectbox(key="selected_app").set_value(17).run()  # a Saved application
    assert "Allowed next statuses: Applied, Withdrawn." in all_text(app)
    move = next(s for s in app.selectbox if s.label == "Move to")
    assert move.options == ["Applied", "Withdrawn"]
    move.set_value("Applied")
    click(app, "Change status")
    assert "Status changed to Applied." in all_text(app)
    history = app.dataframe[-1].value  # the status history table, newest first
    assert list(history["To"]) == ["Applied", "Saved"]


def test_mark_done_lowers_the_sidebar_count(app):  # AC8, AC9
    go_to(app, "Follow-ups")
    assert "Overdue (4)" in [s.value for s in app.subheader]
    click(app, "Mark done")
    assert "3 overdue" in sidebar_text(app)


def test_postpone_moves_the_follow_up_date(app):  # AC8
    go_to(app, "Follow-ups")
    click(app, "Postpone")
    assert "Follow-up moved to" in all_text(app)
    assert "3 overdue" in sidebar_text(app)


def test_match_shows_evidence_then_overlap_with_the_caption(app):  # AC15, AC16
    go_to(app, "Match")
    app.selectbox(key="match_app").set_value(1).run()
    click(app, "Compare")
    subheaders = [s.value for s in app.subheader]
    assert any(s.startswith("Matched skills (") for s in subheaders)
    assert any(s.startswith("Missing skills (") for s in subheaders)
    assert any(m.value.startswith("**Rough text overlap: ") for m in app.markdown)
    assert OVERLAP_CAPTION in [c.value for c in app.caption]
    count = app.session_state.conn.execute("SELECT COUNT(*) FROM match_results").fetchone()[0]
    assert count == 1


def test_match_with_no_job_text_asks_for_it(app):  # AC17
    text_input(app, "Company (required)").set_value("Quick Co")
    text_input(app, "Role (required)").set_value("Analyst")
    click(app, "Save application")
    go_to(app, "Match")
    app.selectbox(key="match_app").set_value(19).run()
    click(app, "Compare")
    assert NO_JOB_TEXT_MESSAGE in [w.value for w in app.warning]
    assert OVERLAP_CAPTION not in [c.value for c in app.caption]


def test_short_pasted_resume_is_refused(app):  # AC11
    go_to(app, "Match")
    next(t for t in app.text_input if t.label == "Version name (unique)").set_value("v2")
    next(t for t in app.text_area if t.label.startswith("Or paste")).set_value("too short")
    click(app, "Save resume")
    assert any("too short" in e.value for e in app.error)


def test_dashboard_shows_funnel_and_rates_with_counts(app):  # AC19-AC22
    go_to(app, "Dashboard")
    labels = [m.label for m in app.metric]
    assert "Ended as Rejected" in labels and "Median days to reply" in labels
    by_source = app.dataframe[0].value
    linkedin = by_source[by_source["Source"] == "LinkedIn"].iloc[0]
    assert "%" in linkedin["Response rate"]  # 10 applications: a percentage is shown
    small = by_source[by_source["Applications"] < 10]
    assert not small["Response rate"].str.contains("%").any()


def test_settings_shows_ai_off_and_disabled(app):  # AC30
    go_to(app, "Settings")
    assert "AI suggestions (optional)" in [s.value for s in app.subheader]
    assert "AI: **Off**" in [m.value for m in app.markdown]
    assert app.toggle[0].disabled and not app.toggle[0].value
    assert "not a hiring score" in all_text(app)


def test_delete_needs_the_exact_word(app):  # AC26
    go_to(app, "Settings")
    text_input(app, "Type DELETE to confirm").set_value("delete")
    click(app, "Delete all my data")
    assert any("Nothing was deleted" in e.value for e in app.error)
    assert db.count_applications(app.session_state.conn) == 18

    text_input(app, "Type DELETE to confirm").set_value("DELETE")
    click(app, "Delete all my data")
    assert db.count_applications(app.session_state.conn) == 0
    assert "0 overdue" in sidebar_text(app)
    go_to(app, "Applications")
    assert EMPTY_DEMO_MESSAGE in [i.value for i in app.info]
    go_to(app, "Dashboard")  # AC23: zero applications
    assert NO_APPLICATIONS_MESSAGE in [i.value for i in app.info]


def test_local_mode_empty_register_points_to_add_and_import(monkeypatch, tmp_path):  # AC3
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("JOBS_DB_PATH", str(tmp_path / "jobs.db"))
    at = AppTest.from_file(APP, default_timeout=90)
    at.run()
    assert not at.exception, at.exception
    assert [i.value for i in at.info] == [EMPTY_MESSAGE]


def test_csv_import_shows_the_per_row_report(app):  # AC25
    go_to(app, "Settings")
    captions = [c.value for c in app.caption]
    assert DATES_HINT in captions
    assert "Choose a CSV file to enable Import." in captions
    data = (b"company,role,status,applied_date\n"
            b"New Example Co,Analyst,Applied,2026-11-30\n"
            b",Analyst,Applied,2026-11-30\n")
    app.file_uploader[0].set_value(("mine.csv", data, "text/csv")).run()
    assert "Choose a CSV file to enable Import." not in [c.value for c in app.caption]
    click(app, "Import")
    assert "Import finished: 1 imported, 1 rejected." in all_text(app)
    report = app.dataframe[0].value
    assert list(report["Row"]) == [3] and list(report["Reason"]) == ["Company is required."]
    assert db.count_applications(app.session_state.conn) == 19


def test_docx_resume_upload_is_saved(app):  # AC10
    document = docx.Document()
    document.add_paragraph("Made-up resume: I build Power BI reports and write SQL every day.")
    buffer = io.BytesIO()
    document.save(buffer)
    go_to(app, "Match")
    next(t for t in app.text_input if t.label == "Version name (unique)").set_value("Upload v1")
    app.file_uploader[0].set_value(("resume.docx", buffer.getvalue(), "application/octet-stream"))
    click(app, "Save resume")
    assert "Resume saved." in all_text(app)
    assert "Upload v1" in app.selectbox(key="match_resume").options


def test_dashboard_and_match_say_what_to_do(app):  # requirements section 5 ("so what?")
    go_to(app, "Dashboard")
    text = all_text(app)
    assert "set your follow-up delay" in text
    assert "Compare months before and after a change" in text
    go_to(app, "Match")
    click(app, "Compare")
    assert "reword the line" in all_text(app)  # the demo resume has a negated skill
