"""Job Application Tracker: the Streamlit screens.

Screen code only. Input checks, SQL, status rules, follow-ups, matching and dashboard figures
live in src/jobs, where they are unit-tested without Streamlit.
Run: streamlit run app.py

Stored text (company, notes, job text, resume lines) is only shown in tables, text inputs and
st.text, never in markdown or HTML, so whatever a user typed is displayed exactly as typed.
"""

import os
import sys
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))  # `import jobs` uninstalled

# jobs.matching imports scikit-learn, which takes several seconds the first time. Importing it
# here pays that cost once when the app starts, not on the first Compare click (NFR1).
from jobs import ai, csv_io, demo, matching, redact, reports, resumes
from jobs.applications import (
    SOURCES,
    ApplicationForm,
    add_application,
    change_status,
    edit_application,
    form_from_application,
    get_application,
    history,
    list_applications,
    list_message,
)
from jobs.documents import DocumentError, read_pasted_text, read_resume_file
from jobs.errors import InputError
from jobs.followups import FollowUpItem, due_followups, mark_done, postpone
from jobs.skills import SkillsFileError, load_skills
from jobs.status import ALLOWED_MOVES, STATUSES

PAGES = ["Applications", "Follow-ups", "Match", "Dashboard", "Settings"]
DEMO_NOTICE = "Use sample files only. This demo shares a public server."
AI_WARNING = ("AI can be wrong. Check every line it suggests before you use it, and use only "
              "what is true about you.")
AI_SUGGESTION_LABEL = "AI suggestion, can be wrong, check every line"
CONFIRM_LABEL = "I have checked this text and want to send it"
MARKER_MESSAGE = ("The text contains <<< or >>>. Remove them, then send again: the app uses them "
                  "to mark where your text starts and ends.")
AI_STATE = ["ai_preview", "ai_result", "ai_decisions"]
ALL = "All"

st.set_page_config(page_title="Job Application Tracker", layout="wide")


# ---------------------------------------------------------------- shared helpers

def connection():
    """One database per browser session: in memory with the sample in demo mode, else the file."""
    if "conn" not in st.session_state:
        st.session_state.conn, st.session_state.demo = demo.open_database(os.environ, date.today())
    return st.session_state.conn


@st.cache_resource
def skill_dictionary():
    """config/skills.yaml, read once per server process. A bad file raises SkillsFileError,
    which is not cached, so a fixed file is picked up on the next try."""
    return load_skills()


def widget_key(name: str) -> str:
    """A widget key that changes after every save. Forms then show the saved values (or are
    cleared) instead of what was typed before the save."""
    return f"{name}_{st.session_state.get('saves', 0)}"


def saved(message: str) -> None:
    """Reload the page so every part (including the sidebar count) shows the change, and show
    `message` at the top. Messages are fixed text, never text the user typed."""
    st.session_state.saves = st.session_state.get("saves", 0) + 1
    st.session_state.flash = message
    st.rerun()


def show_flash() -> None:
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))


def to_date(iso_text: str | None) -> date | None:
    return date.fromisoformat(iso_text) if iso_text else None


def application_label(application: dict) -> str:
    return f"#{application['id']}  {application['company']} - {application['role']}"


def table(rows: list[dict], columns: dict[str, str]) -> None:
    """Rows as a plain-text table with readable column names, or "None." when empty."""
    if not rows:
        st.caption("None.")
        return
    frame = pd.DataFrame(rows, columns=list(columns)).rename(columns=columns)
    st.dataframe(frame, hide_index=True)


# ---------------------------------------------------------------- Applications

def page_applications(conn, today: date, is_demo: bool) -> None:
    st.header("Applications")
    add_form(conn, today)
    shown = applications_table(conn, is_demo)
    if not shown:
        return
    labels = {row["id"]: application_label(row) for row in shown}
    app_id = st.selectbox("Open an application", list(labels), format_func=labels.get,
                          key="selected_app")
    application = get_application(conn, app_id)
    show_details(application)
    status_change(conn, application, today)
    edit_form(conn, application, today)
    show_history(conn, app_id)


def add_form(conn, today: date) -> None:
    st.subheader("Add an application")
    with st.form("add"):
        st.caption("Quick path: company, role, source and status, then Save. "
                   "Everything else is optional.")
        start = ApplicationForm(company="", role="")
        company, role, source = main_fields("add", start)
        status = st.selectbox("Status", STATUSES, index=STATUSES.index("Applied"),
                              key=widget_key("add_status"))
        with st.expander("More details (optional)"):
            details = detail_fields("add", start)
        form = replace(details, company=company, role=role, source=source)
        if st.form_submit_button("Save application"):
            try:
                app_id = add_application(conn, form, status, today)
            except InputError as problem:
                st.error(str(problem))
            else:
                saved(f"Saved application #{app_id}.")


def main_fields(prefix: str, start: ApplicationForm) -> tuple[str, str, str]:
    """Company, role and source: the fields shared by the Add and Edit forms."""
    company = st.text_input("Company (required)", start.company, key=widget_key(f"{prefix}_co"))
    role = st.text_input("Role (required)", start.role, key=widget_key(f"{prefix}_role"))
    sources = ["", *SOURCES]
    source = st.selectbox("Source", sources, index=sources.index(start.source),
                          format_func=lambda name: name or "(not set)",
                          key=widget_key(f"{prefix}_source"))
    return company, role, source


def detail_fields(prefix: str, start: ApplicationForm) -> ApplicationForm:
    """The optional fields, pre-filled from `start`. Company, role and source are copied from
    `start`; the caller puts in what was typed in main_fields."""
    return replace(
        start,
        location=st.text_input("Location", start.location, key=widget_key(f"{prefix}_loc")),
        link=st.text_input("Link (http:// or https://)", start.link,
                           key=widget_key(f"{prefix}_link")),
        job_text=st.text_area("Job description (up to 20,000 characters)", start.job_text,
                              height=150, key=widget_key(f"{prefix}_job")),
        applied_date=st.date_input("Applied date", to_date(start.applied_date),
                                   format="YYYY-MM-DD", key=widget_key(f"{prefix}_applied")),
        follow_up_date=st.date_input("Follow-up date", to_date(start.follow_up_date),
                                     format="YYYY-MM-DD", key=widget_key(f"{prefix}_follow")),
        notes=st.text_area("Notes", start.notes, key=widget_key(f"{prefix}_notes")),
    )


def applications_table(conn, is_demo: bool) -> list[dict]:
    """Filters and the table (AC3). Returns the rows shown."""
    st.subheader("All applications")
    status_box, source_box, search_box = st.columns(3)
    status = status_box.selectbox("Status", [ALL, *STATUSES], key="filter_status")
    source = source_box.selectbox("Source", [ALL, *SOURCES], key="filter_source")
    search = search_box.text_input("Search company or role", key="filter_search")
    try:
        shown = list_applications(conn, status if status != ALL else None,
                                  source if source != ALL else None, search)
    except InputError as problem:
        st.error(str(problem))
        return []
    message = list_message(conn, shown, is_demo)
    if message:
        st.info(message)
        return []
    table(shown, {"id": "ID", "company": "Company", "role": "Role", "source": "Source",
                  "status": "Status", "applied_date": "Applied", "follow_up_date": "Follow up"})
    return shown


def show_details(application: dict) -> None:
    st.subheader("Selected application")
    table([application], {"company": "Company", "role": "Role", "location": "Location",
                          "source": "Source", "status": "Status", "link": "Link"})
    with st.expander("Job description and notes"):
        st.text(application["job_text"] or "(no job description)")
        st.text(application["notes"] or "(no notes)")


def status_change(conn, application: dict, today: date) -> None:
    """Only the allowed next statuses are offered (AC4); the logic checks the move again."""
    allowed = ALLOWED_MOVES[application["status"]]
    if not allowed:
        st.caption(f"Status: {application['status']}. This status is final.")
        return
    st.caption(f"Status: {application['status']}. Allowed next statuses: {', '.join(allowed)}.")
    new_box, button_box = st.columns([3, 1])
    to_status = new_box.selectbox("Move to", allowed, key=widget_key("move_to"))
    if button_box.button("Change status"):
        try:
            change_status(conn, application["id"], to_status, today)
        except InputError as problem:
            st.error(str(problem))
        else:
            saved(f"Status changed to {to_status}.")


def edit_form(conn, application: dict, today: date) -> None:
    with st.expander("Edit this application"), st.form("edit"):
        prefix = f"edit{application['id']}"
        start = form_from_application(application)
        company, role, source = main_fields(prefix, start)
        details = detail_fields(prefix, start)
        form = replace(details, company=company, role=role, source=source)
        if st.form_submit_button("Save changes"):
            try:
                edit_application(conn, application["id"], form, today)
            except InputError as problem:
                st.error(str(problem))
            else:
                saved("Changes saved.")


def show_history(conn, app_id: int) -> None:
    st.subheader("Status history (newest first)")
    rows = [{**row, "from_status": row["from_status"] or "(added)"}
            for row in history(conn, app_id)]
    table(rows, {"changed_at": "Date", "from_status": "From", "to_status": "To"})
    st.caption("A long gap since the last change means the application has stalled: follow "
               "up, or close it as No reply or Withdrawn.")


# ---------------------------------------------------------------- Follow-ups

def page_followups(conn, today: date) -> None:
    st.header("Follow-ups")
    due = due_followups(conn, today)
    if not due.overdue and not due.due_today:
        st.info("Nothing to follow up today.")
        return
    st.caption("Who to contact today: send the follow-up and mark it done, postpone it, or "
               "move the application to No reply or Withdrawn on the Applications page.")
    st.subheader(f"Overdue ({len(due.overdue)})")
    followup_table(due.overdue)
    st.subheader(f"Due today ({len(due.due_today)})")
    followup_table(due.due_today)
    followup_actions(conn, due.overdue + due.due_today, today)


def followup_table(items: list[FollowUpItem]) -> None:
    table([asdict(item) for item in items],
          {"company": "Company", "role": "Role", "status": "Status",
           "follow_up_date": "Follow-up date", "days_overdue": "Days overdue"})


def followup_actions(conn, items: list[FollowUpItem], today: date) -> None:
    st.subheader("Act on a follow-up")
    labels = {item.id: f"#{item.id}  {item.company} - {item.role}" for item in items}
    app_id = st.selectbox("Follow-up", list(labels), format_func=labels.get,
                          key="followup_pick")
    done_box, days_box, postpone_box = st.columns(3)
    if done_box.button("Mark done"):
        mark_done(conn, app_id, today)
        saved("Marked as followed up. A note was added and the follow-up date cleared.")
    days = days_box.number_input("Postpone by (days, 1-30)", min_value=1, max_value=30,
                                 value=7, step=1, key="postpone_days")
    if postpone_box.button("Postpone"):
        try:
            new_date = postpone(conn, app_id, days, today)
        except InputError as problem:
            st.error(str(problem))
        else:
            saved(f"Follow-up moved to {new_date}.")


# ---------------------------------------------------------------- Match

def page_match(conn, is_demo: bool) -> None:
    st.header("Match")
    st.caption("Compare a saved resume with an application's job text, skill by skill. "
               "The evidence lines come first so you can check every result.")
    compare_section(conn, is_demo)
    add_resume(conn, is_demo)


def compare_section(conn, is_demo: bool) -> None:
    applications = list_applications(conn)
    if not applications:
        st.info("No applications yet. Add one on the Applications page.")
        return
    saved_resumes = resumes.list_resumes(conn)
    if not saved_resumes:
        st.info(matching.NO_RESUME_MESSAGE)
        return
    app_labels = {row["id"]: application_label(row) for row in applications}
    resume_labels = {row["id"]: row["version_name"] for row in saved_resumes}
    app_box, resume_box = st.columns(2)
    app_id = app_box.selectbox("Application", list(app_labels), format_func=app_labels.get,
                               key="match_app")
    resume_id = resume_box.selectbox("Resume", list(resume_labels),
                                     format_func=resume_labels.get, key="match_resume")
    if st.button("Compare"):
        # A new comparison starts the AI section again from the beginning.
        clear_match_state()
        try:
            report = matching.run_match(conn, app_id, resume_id, skill_dictionary())
        except (InputError, SkillsFileError) as problem:
            st.warning(str(problem))
            return
        st.session_state.match = {"pair": (app_id, resume_id), "report": report}
    # The result is kept in the session, so ticking a box in the AI section (which reruns the
    # page) does not hide it. Choosing another application or resume hides it.
    match = st.session_state.get("match")
    if match is None or match["pair"] != (app_id, resume_id):
        return
    show_match_report(match["report"])
    ai_suggestions_section(conn, is_demo, app_id, resume_id)


def clear_match_state() -> None:
    for name in ["match", *AI_STATE]:
        st.session_state.pop(name, None)


def show_match_report(report: matching.MatchReport) -> None:
    """Evidence first, then the rough overlap with its fixed caption (AC15, AC16)."""
    if report.message:
        st.info(report.message)
    if report.similarity is not None:
        st.subheader(f"Matched skills ({len(report.matched)})")
        st.caption("Put these lines first in your application: they are your evidence.")
        table([asdict(item) for item in report.matched],
              {"skill": "Skill", "resume_line": "Resume line", "job_line": "Job line"})
        st.subheader(f"Missing skills ({len(report.missing)})")
        st.caption("Add a skill to the resume only if it is true; otherwise learn it or skip "
                   "the role.")
        table([asdict(item) for item in report.missing],
              {"skill": "Skill", "job_line": "Job line that asks for it"})
    if report.negated:
        st.subheader(f"Mentioned but negated in the resume ({len(report.negated)})")
        table([asdict(item) for item in report.negated],
              {"skill": "Skill", "resume_line": "Resume line"})
        st.caption("If you do have the skill, reword the line; if you don't, leave it out "
                   "and treat the skill as missing.")
    if report.overlap_label:
        st.markdown(f"**{report.overlap_label}**")
        st.caption(matching.OVERLAP_CAPTION)


# ---------------------------------------------------------------- Match: AI suggestions

def ai_suggestions_section(conn, is_demo: bool, app_id: int, resume_id: int) -> None:
    """Optional AI wording suggestions (AC31, AC33-AC39). Live only in local mode with a key
    and the Settings switch on; otherwise the saved example, and the provider is never
    called (AC39)."""
    st.subheader("AI wording suggestions (optional)")
    available, message = ai.ai_status(st.session_state.get("ai_on", False))
    if is_demo or not available:
        st.info("Demo mode: no AI service is called." if is_demo else message)
        if not is_demo and message == ai.NO_KEY_MESSAGE:
            st.caption(ai.NO_KEY_HINT)
        show_example_output(conn)
        return
    st.warning(AI_WARNING)
    if "ai_result" in st.session_state:
        show_ai_result(conn, st.session_state.ai_result)
        if st.button("Start again"):
            for name in AI_STATE:
                st.session_state.pop(name, None)
            st.rerun()
        return
    if "ai_preview" in st.session_state:
        confirm_and_send(conn, st.session_state.ai_preview)
        return
    st.caption("Nothing is sent until you have checked the exact text and confirmed it. "
               f"Each text can be up to {ai.MAX_TEXT_CHARS:,} characters.")
    if st.button("Prepare the text to send"):
        try:
            st.session_state.ai_preview = prepare_preview(conn, app_id, resume_id)
        except InputError as problem:
            st.error(str(problem))
            return
        st.rerun()


def show_example_output(conn) -> None:
    pair, result = ai.example_output(skill_dictionary())
    with st.expander("The made-up resume and job text this example belongs to"):
        st.text(pair["resume_text"])
        st.text(pair["job_text"])
    show_ai_result(conn, result)


def prepare_preview(conn, app_id: int, resume_id: int) -> dict:
    """Step 1: redact both texts (AC32). The marker strings are neutralised here, not later,
    so the text the user checks is exactly the text that is sent (AC33)."""
    resume = redact.redact(resumes.get_resume(conn, resume_id)["text"])
    job = redact.redact(get_application(conn, app_id)["job_text"])
    counts = [{"kind": f"[{kind}]", "resume": resume.counts[kind], "job": job.counts[kind]}
              for kind in resume.counts]
    return {"resume": ai.neutralise(resume.text), "job": ai.neutralise(job.text),
            "counts": counts}


def confirm_and_send(conn, preview: dict) -> None:
    """Steps 1-3 of AC33: what was removed, the exact text in editable boxes, then a tick
    before Send. Whatever is in the boxes when Send is clicked is what is sent."""
    st.markdown("**Step 1. Removed before sending**")
    table(preview["counts"], {"kind": "Replaced with", "resume": "In the resume",
                              "job": "In the job text"})
    st.caption("Names of people and employers are not removed. Edit them out below if you do "
               "not want to send them.")
    st.markdown("**Step 2. The exact text that will be sent (you can edit it)**")
    resume_text = st.text_area("Resume text to send", preview["resume"], height=250,
                               key="ai_resume_text")
    job_text = st.text_area("Job text to send", preview["job"], height=200, key="ai_job_text")
    st.caption(f"Each text can be up to {ai.MAX_TEXT_CHARS:,} characters. Now: resume "
               f"{len(resume_text):,}, job text {len(job_text):,}.")
    st.markdown("**Step 3. Confirm**")
    confirmed = st.checkbox(CONFIRM_LABEL, key="ai_confirm")
    send_box, cancel_box = st.columns(2)
    if cancel_box.button("Cancel"):
        st.session_state.pop("ai_preview")
        st.session_state.flash = "Cancelled. Nothing was sent."
        st.rerun()
    if not send_box.button("Send to AI", disabled=not confirmed):
        return
    # build_user_message would change these strings, so the sent text would differ from the
    # confirmed text. Refuse instead (AC33).
    if ai.neutralise(resume_text) != resume_text or ai.neutralise(job_text) != job_text:
        st.error(MARKER_MESSAGE)
        return
    try:
        result = ai.suggest(conn, resume_text, job_text, skill_dictionary())
    except (InputError, SkillsFileError) as problem:
        st.error(str(problem))
        return
    st.session_state.pop("ai_preview")
    st.session_state.ai_result = result
    st.session_state.ai_decisions = {}
    st.rerun()


def show_ai_result(conn, result: ai.AIResult) -> None:
    """Kept suggestions with Accept and Reject, the dropped count and reasons, and the copy
    box. Suggestion text is shown with st.text, never as markdown (it comes from outside)."""
    if result.label:
        st.info(result.label)
    if result.message:
        st.error(result.message)
        return
    if result.no_evidence:
        st.info("The AI found nothing in your resume that fits this job. No suggestions.")
    if result.all_dropped:
        st.info(ai.ALL_DROPPED_MESSAGE)
    st.caption(f"Suggestions kept after the checks: {len(result.suggestions)}.")
    if result.dropped:
        st.caption(result.dropped_summary())
        show_dropped(result.dropped)
        st.caption("If most suggestions are dropped, do not rely on this prompt or model "
                   "version: check the evaluation results before using it again.")
    decisions = st.session_state.setdefault("ai_decisions", {})
    for number, suggestion in enumerate(result.suggestions):
        show_suggestion(conn, result, number, decisions.get(number))
    accepted = [suggestion.suggested_text for number, suggestion in enumerate(result.suggestions)
                if decisions.get(number) == "accepted"]
    st.markdown("**Copy box (accepted suggestions)**")
    st.caption("Copy what you want into your own resume. The app never changes your saved "
               "resume or applications.")
    st.code("\n".join(accepted) or "(nothing accepted yet)", language=None, wrap_lines=True)


def show_dropped(dropped: list[ai.Dropped]) -> None:
    """What the checks removed and why, so the user can see the checks work. These are never
    offered for Accept."""
    with st.expander(f"Dropped suggestions ({len(dropped)})"):
        for item in dropped:
            st.text(f"Quoted line: {item.suggestion.source_line}")
            st.text(f"Suggested: {item.suggestion.suggested_text}")
            st.text(f"Dropped because: {item.explanation()}")
            st.divider()


def show_suggestion(conn, result: ai.AIResult, number: int, decision: str | None) -> None:
    suggestion = result.suggestions[number]
    with st.container(border=True):
        st.caption(AI_SUGGESTION_LABEL)
        st.text(f"Your line: {suggestion.source_line}")
        st.text(f"Suggested: {suggestion.suggested_text}")
        st.text(f"Reason: {suggestion.reason}")
        if decision:
            st.caption(f"You {decision} this suggestion.")
            return
        accept_box, reject_box = st.columns(2)
        accept_box.button("Accept", key=f"ai_accept_{number}", on_click=decide,
                          args=(conn, result, number, "accepted"))
        reject_box.button("Reject", key=f"ai_reject_{number}", on_click=decide,
                          args=(conn, result, number, "rejected"))


def decide(conn, result: ai.AIResult, number: int, decision: str) -> None:
    """Accept or Reject one suggestion. Accept only puts the text in the copy box (AC37)."""
    decisions = st.session_state.ai_decisions
    decisions[number] = decision
    if result.log_id is not None:  # the saved example has no ai_log row
        chosen = list(decisions.values())
        ai.record_feedback(conn, result.log_id, chosen.count("accepted"),
                           chosen.count("rejected"))


def add_resume(conn, is_demo: bool) -> None:
    with st.expander("Add a resume", expanded=not resumes.list_resumes(conn)):
        if is_demo:
            st.warning(DEMO_NOTICE)
        name = st.text_input("Version name (unique)", placeholder="e.g. Analyst v2",
                             key=widget_key("resume_name"))
        uploaded = st.file_uploader("Upload a .pdf or .docx file (5 MB at most)",
                                    type=["pdf", "docx"], key=widget_key("resume_file"))
        pasted = st.text_area("Or paste the resume text (used when no file is chosen)",
                              height=150, key=widget_key("resume_text"))
        if st.button("Save resume"):
            try:
                resumes.save_resume(conn, name, resume_text(uploaded, pasted))
            except (DocumentError, InputError) as problem:
                st.error(str(problem))
            else:
                saved("Resume saved.")


def resume_text(uploaded, pasted: str) -> str:
    """Text of the uploaded file, or of the pasted text when no file is chosen."""
    if uploaded is not None:
        return read_resume_file(uploaded.name, uploaded.getvalue())
    return read_pasted_text(pasted)


# ---------------------------------------------------------------- Dashboard

def page_dashboard(conn) -> None:
    st.header("Dashboard")
    figures = reports.build_dashboard(conn)
    if figures.message:
        st.info(figures.message)
        return
    show_funnel(figures.funnel)
    show_weekly(figures.weekly)
    show_rates(figures)


def bar_chart(frame: pd.DataFrame, x: str, y: str, alt: str) -> None:
    """One-colour bar chart with the value written on every bar, so it is not colour-only."""
    fig = px.bar(frame, x=x, y=y, text=y)
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(type="category", title=None)
    fig.update_layout(margin={"t": 20, "b": 10}, height=300)
    st.plotly_chart(fig, alt=alt)


def show_funnel(funnel: dict[str, int]) -> None:
    st.subheader("Funnel")
    stages = pd.DataFrame({"Stage": list(reports.FUNNEL_STAGES),
                           "Applications": [funnel[s] for s in reports.FUNNEL_STAGES]})
    bar_chart(stages, "Stage", "Applications",
              "Bar chart of how many applications ever reached each stage")
    ended = st.columns(len(reports.ENDED_STATUSES))
    for box, status in zip(ended, reports.ENDED_STATUSES):
        box.metric(f"Ended as {status}", funnel[status])
    st.caption("Many applied but few Screening: fix the resume or target roles. Many Screening "
               "but few Interview: practise screening calls.")


def show_weekly(weekly: pd.DataFrame) -> None:
    st.subheader("Applications per week")
    if weekly.empty:
        st.caption("No applied dates yet.")
        return
    frame = pd.DataFrame({"Week starting (Monday)": weekly["week_start"].astype(str),
                          "Applications": weekly["applications"]})
    bar_chart(frame, "Week starting (Monday)", "Applications",
              "Bar chart of applications per week by applied date")
    st.caption("A drop in a week: schedule time, or adjust your weekly target.")


def show_rates(figures: reports.Dashboard) -> None:
    st.subheader("Response and interview rates")
    total = figures.total
    response, interview, median = st.columns(3)
    response.metric("Response rate", rate_text(total["response_rate"], total["response_percent"]))
    interview.metric("Interview rate",
                     rate_text(total["interview_rate"], total["interview_percent"]))
    median.metric("Median days to reply", figures.median_days_text)
    if total["note"]:
        st.caption(total["note"])
    st.caption("Use the median days to reply to set your follow-up delay: follow up a little "
               "after the usual reply time.")
    st.markdown("**By source**")
    rate_table(figures.by_source, "Source")
    st.caption("Spend more time on sources that reply; change or drop sources with many "
               "applications and no replies.")
    st.markdown("**By month applied**")
    rate_table(figures.by_month, "Month")
    st.caption("A response counts when an application reached Screening, Interview, Offer or "
               "Rejected. Percentages are shown only for groups of 10 or more applications.")
    st.caption("Compare months before and after a change (new resume, new sources) to see if "
               "it helped; with small counts, one reply changes the picture, so do not "
               "over-read them.")


def rate_text(count_text: str, percent) -> str:
    """Counts such as "2 of 5", plus "(80%)" when the group is big enough for a percentage."""
    return count_text if pd.isna(percent) else f"{count_text} ({int(percent)}%)"


def rate_table(rates: pd.DataFrame, group_label: str) -> None:
    rows = [{
        "group": row.group,
        "applications": row.applications,
        "response": rate_text(row.response_rate, row.response_percent),
        "interview": rate_text(row.interview_rate, row.interview_percent),
        "note": row.note,
    } for row in rates.itertuples()]
    table(rows, {"group": group_label, "applications": "Applications",
                 "response": "Response rate", "interview": "Interview rate", "note": "Note"})


# ---------------------------------------------------------------- Settings

def page_settings(conn, today: date, is_demo: bool) -> None:
    st.header("Settings")
    ai_section(is_demo)
    data_notice()
    export_section(conn)
    import_section(conn, today, is_demo)
    delete_section(conn)


def ai_section(is_demo: bool) -> None:
    """The AI switch (AC31). It can be turned on only in local mode with a key; the key itself
    is never read here, only whether there is one."""
    st.subheader("AI suggestions (optional)")
    can_switch = ai.has_api_key() and not is_demo
    # Kept in "ai_on", not a widget key, so the choice survives moving between pages.
    switch_on = st.toggle("Use AI wording suggestions",
                          value=st.session_state.get("ai_on", False) and can_switch,
                          disabled=not can_switch)
    st.session_state.ai_on = switch_on and can_switch
    st.markdown(f"AI: **{'On' if st.session_state.ai_on else 'Off'}**")
    if is_demo:
        st.caption("The demo never calls an AI service. The Match page shows a saved example.")
    elif not can_switch:
        st.caption(f"{ai.NO_KEY_MESSAGE}. To use AI, install requirements-ai.txt and put your "
                   f"own key in .env as {ai.KEY_NAME}.")
    elif not ai.package_installed():
        # Said here, so the user does not find out only after clicking Send.
        st.warning(ai.NOT_INSTALLED_MESSAGE)
    st.warning(AI_WARNING)
    st.caption(f"Model: {ai.MODEL}. When AI is on, the Match page removes contact details, shows "
               "you the exact text, and sends it only after you tick the box. Every other "
               "feature works without AI.")


def data_notice() -> None:
    st.subheader("Your data")
    st.markdown("""
- **Local only.** Run on your own computer, everything stays in one SQLite file on that
  computer. The tool makes no network calls, unless you turn AI on: then only the text you
  check and confirm on the Match page is sent to Anthropic, and only when you click Send.
- **Resume text is personal data.** It is stored only in that file. Delete it below when you
  no longer need it.
- **The hosted demo** uses made-up sample data. Anything you change there lasts only for your
  browser session. Use sample files only.
""")
    st.subheader("Limitations")
    st.markdown("""
- The match uses a fixed dictionary of skill words (`config/skills.yaml`). A skill not in the
  dictionary is not seen. The match is **not a hiring score** and says nothing about your
  chances.
- Negation ("no experience in SQL") is recognised for a short list of phrases only.
- AI can be wrong. Check every line it suggests before using it.
- Redaction (used before any AI request) removes contact details and ID numbers, but **names
  of people and employers are not removed**.
- PDF tables and columns may be read in the wrong order; a scanned PDF has no text, so paste
  the text instead.
""")


def export_section(conn) -> None:
    st.subheader("Export")
    applications_box, history_box = st.columns(2)
    applications_box.download_button("Download applications (CSV)",
                                     csv_io.export_applications_csv(conn),
                                     file_name="applications.csv", mime="text/csv")
    history_box.download_button("Download status history (CSV)",
                                csv_io.export_history_csv(conn),
                                file_name="status_history.csv", mime="text/csv")
    st.caption("Every field of every row. Text that a spreadsheet would run as a formula is "
               "exported with a ' in front, so it shows as text.")


def import_section(conn, today: date, is_demo: bool) -> None:
    st.subheader("Import applications from CSV")
    if is_demo:
        st.warning(DEMO_NOTICE)
    st.caption(csv_io.DATES_HINT)
    st.download_button("Download the CSV template", csv_io.template_csv(),
                       file_name="applications_template.csv", mime="text/csv",
                       help=f"The column names only. Required: company, role, status. "
                            f"{csv_io.DATES_HINT}")
    uploaded = st.file_uploader("CSV file (5 MB at most)", type=["csv"],
                                key=widget_key("import_file"))
    if uploaded is None:
        st.caption("Choose a CSV file to enable Import.")
    if st.button("Import", disabled=uploaded is None):
        try:
            result = csv_io.import_applications_csv(conn, uploaded.name, uploaded.getvalue(),
                                                    today)
        except InputError as problem:
            st.error(str(problem))
        else:
            st.session_state.import_result = result
            saved(f"Import finished: {result.rows_ok} imported, {result.rows_rejected} rejected.")
    show_import_report(st.session_state.get("import_result"))


def show_import_report(result: csv_io.ImportResult | None) -> None:
    """The last import's per-row report (AC25): every rejected row with its reason."""
    if result is None:
        return
    st.caption(f"Last import: {result.data_rows} data rows, {result.rows_ok} imported, "
               f"{result.rows_rejected} rejected ({len(result.duplicates)} of them duplicates).")
    table([asdict(row) for row in result.rejected],
          {"row_number": "Row", "reason": "Reason"})
    if result.ignored_columns:
        st.caption(f"Columns ignored: {', '.join(result.ignored_columns)}")


def delete_section(conn) -> None:
    st.subheader("Delete all my data")
    st.write("Removes every application, status change, resume, match result and AI log row. "
             "This cannot be undone.")
    typed = st.text_input("Type DELETE to confirm", key=widget_key("delete_word"))
    if st.button("Delete all my data"):
        try:
            csv_io.delete_all_data(conn, typed)
        except InputError as problem:
            st.error(str(problem))
        else:
            st.session_state.pop("import_result", None)
            clear_match_state()
            saved("All data deleted.")


# ---------------------------------------------------------------- main

conn = connection()
today = date.today()
is_demo = st.session_state.demo
st.sidebar.title("Job Application Tracker")
if is_demo:
    st.sidebar.info("Demo mode: made-up sample data. Changes last for this browser session only.")
else:
    st.sidebar.caption(f"Local mode: data saved in `{demo.local_db_path(os.environ)}`")
page = st.sidebar.radio("Page", PAGES)
# Shown on every page, so a due follow-up is not missed by never opening Follow-ups (AC9).
st.sidebar.markdown(f"Follow-ups: **{due_followups(conn, today).sidebar_label}**")
show_flash()

if page == "Applications":
    page_applications(conn, today, is_demo)
elif page == "Follow-ups":
    page_followups(conn, today)
elif page == "Match":
    page_match(conn, is_demo)
elif page == "Dashboard":
    page_dashboard(conn)
else:
    page_settings(conn, today, is_demo)
