# User acceptance testing (UAT)

Status: **not yet run with a real tester.** The scenario table, feedback table and sign-off
below are **empty on purpose**. They are filled in by hand after a real person (not the author,
not an AI) has tried the app. Nothing in them is a result until a tester's role or first name
and a date are written next to it.

The two "Pre-UAT dry run (AI)" sections at the end were produced by an AI persona to catch
obvious problems before the real session. **They are not UAT results and not a sign-off.**

Scenarios come from `docs/requirements.md` section 8 (plan: log five applications; update two;
compare one resume; export; delete all). Success measure (requirements section 4): a real user
finishes **5 of 5** core scenarios without help, and logs one application by the quick path in
under 1 minute. Scenario 6 (the AI example) is an extra and does not count towards 5 of 5.

## Scenarios and results (real tester, empty until the session)

Tester: record a role or first name only, and only with the tester's permission.

| # | Scenario | Steps | Expected | Actual | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| 1 | Log five applications (AC1, AC2, AC3) | Applications page: add five applications, at least one by the quick path (company, role, source, status, Save) while the session lead times it, and one with a link, an applied date and notes. Try one with no company. | Each saved with "Saved application #N."; the quick path takes under 1 minute; the one with no company shows "Company is required." and is not saved; all five appear in the table | | | | |
| 2 | Update the status of two and read their history (AC4, AC5, AC6) | Applications page: open two of them, move each to its next status with Change status, read Status history. | Move to offers only the allowed next statuses; each move adds a history row, newest first; a move to Applied sets a follow-up date 7 days later | | | | |
| 3 | Compare one resume with one posting (AC10, AC15, AC16) | Match page: choose application #1 and the demo resume, click Compare, read the result from top to bottom. | Matched skills with the resume line and the job line, missing skills with the job line, then "Rough text overlap: NN%" with the caption that it is not a hiring score | | | | |
| 4 | Export and open the file (AC24) | Settings page: Download applications (CSV), open it in Excel or Google Sheets. | One row per application, every field present, no cell runs as a formula | | | | |
| 5 | Delete all data (AC26) | Settings page: type `delete`, click Delete all my data; then type `DELETE` and click again. Open Applications and Dashboard. | The first try deletes nothing and says why; the second empties everything; the pages show empty-state messages, no error | | | | |
| 6 (extra) | Look at the AI example (AC37, AC39) | After scenario 3, scroll to "AI wording suggestions (optional)". Read the example, open "Dropped suggestions". | Labelled "Example output (saved, not a live AI call)"; each suggestion labelled "AI suggestion, can be wrong, check every line"; the dropped one shows why; nothing is sent anywhere | | | | |

## Real-UAT script (for the tester, about 20 minutes)

Thank you for helping. You do not need any technical knowledge. You are testing the app, not
yourself: if something is confusing, that is a useful result. Please say out loud what you are
thinking, and do not ask for help unless you are stuck for more than a minute.

**Before you start**

- Open <https://job-application-tracker-demo.streamlit.app> on a computer (Chrome, Edge or
  Firefox). If it says the app is asleep, click the button and wait about a minute.
- **Use only made-up details.** Do not type your own applications or upload your own resume:
  this is a public test server. The app already holds 18 made-up applications and a made-up
  resume. Anything you change lasts only for your browser session.
- Pages are in the left sidebar: Applications, Follow-ups, Match, Dashboard, Settings.

**Task 1: log five applications (about 6 minutes)**

1. Go to **Applications**. Under **Add an application**, type a made-up company and role, choose
   a source, leave the status as Applied, and click **Save application**. (The session lead
   times this one.)
2. Add four more. For one of them, open **More details (optional)** and fill in a link, an
   applied date and a note.
3. Try to save one with the company left empty. What does the page say?
4. Find your five applications in the table. Try the **Search** box with part of a company
   name.

**Task 2: update two of them (about 4 minutes)**

1. Under **Open an application**, pick one of yours.
2. Look at **Move to**: which statuses are offered? Choose one and click **Change status**.
3. Read **Status history**. Is the change there, with today's date?
4. Do the same for a second application.

**Task 3: compare a resume with a job (about 4 minutes)**

1. Go to **Match**. Choose application **#1** and the resume **Demo resume (made up)**, then
   click **Compare**.
2. Read the result from the top. Which skills match, and which line of the resume shows each
   one? Which skills are missing?
3. What does the **Rough text overlap** line tell you? Would you use it to decide whether to
   apply?
4. (Extra) Scroll down to **AI wording suggestions (optional)**. Read the example and open
   **Dropped suggestions**. Is it clear that this is a saved example and that nothing was sent?

**Task 4: export (about 3 minutes)**

1. Go to **Settings** and click **Download applications (CSV)**.
2. Open the file in Excel or Google Sheets. Are your five applications there? Is every column
   readable?

**Task 5: delete everything (about 2 minutes)**

1. Still on **Settings**, under **Delete all my data**, type `delete` (lower case) and click the
   button. What happens?
2. Now type `DELETE` and click again.
3. Open **Applications** and **Dashboard**. What do they show?

**Afterwards (1 minute)**

- Which task was hardest, and why?
- Was any word or message unclear?
- Would you use this for your own job search? What would stop you?

The person running the session writes what happened in the table above (Actual, Pass/Fail),
the tester's role or first name (with permission) and the date.

## Feedback and follow-up (empty until the session)

| # | Feedback from the tester | Action | Issue / commit |
|---|---|---|---|
| | | | |

## Sign-off (empty until the session)

To be completed by the real tester or stakeholder. An AI persona never signs off.

| Name or role | Date | Decision (accept / accept with changes / reject) | Comments |
|---|---|---|---|
| | | | |

## Pre-UAT dry run (AI)

**AI persona run, not real UAT and not a sign-off.** An AI end-user persona (az-user) walked
through the core scenarios and many edge cases before the real session, to catch obvious
problems.

Run 2026-12-05 on `main` at `15bf425` (before the AI screens were merged), Windows 10, Python
3.12.14. Method: Streamlit `AppTest` in demo mode and in local mode on a temporary database,
plus direct calls to the `jobs` functions and the daily script, with outbound network blocked;
throwaway scripts kept outside the repository. Not a real browser: where a note says
"AppTest-level", the browser's own widget behaviour was not checked.

**US5 (the AI screens) was not in this run**: they were not on `main` yet. They had their own
dry run, in the next section.

Result: **126 of 133 checks passed**: 120 of 125 scenario rows plus 6 of 8 setup checks.

### Setup checks

| ID | Check | Pass/Fail | Note |
|---|---|---|---|
| S-02 | Virtual environment for the run | Fail | The persona's venv was made with `uv` and has no `pip`. A setup artifact, not an app fault: the README's `py -3.12 -m venv .venv` creates a venv that includes `pip`. |
| S-06 | `docs/testing.md` test count against a fresh `pytest` run | Fail | The recorded count was stale (written before the last tests were added). Fixed in the docs pass (#17): `docs/testing.md` now records the count from a fresh run. |
| S-01, S-03, S-04, S-05, S-07, S-08 | The other setup checks | Pass | |

### Results

| ID | Scenario | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| DEM-00 | Open app in demo mode (DEMO_MODE=1) | No error; sidebar says Demo mode; 18 sample rows | errors=[]; sidebar demo text=True; rows=18 | Pass |
| DEM-01 | Sidebar overdue count on load (sample dates) | Follow-ups: **4 overdue** (sample README: 4 overdue) | Follow-ups: **4 overdue** | Pass |
| US1-01 | Quick path: company, role, source, status Applied, Save | 'Saved application #19.' and row with Applied date today, follow-up +7 days | flash=True; rows=19; row={'ID': 19, 'Company': 'UAT Quick Co', 'Role': 'Data Analyst', 'Source': 'LinkedIn', 'Status': 'Applied', 'Applied': '2026-12-05', 'Follow up': '2026-12-12'}; AppTest run 0.05s (not a human tim... | Pass |
| US1-02 | Full record: every optional field, typed follow-up kept | 'Saved application #20.' Follow-up typed value kept (today -2 days, i.e. overdue) | flash=True; rows=20 | Pass |
| US1-03 | Log five applications (2 full + 3 others, incl. a Saved one) | rows 18 -> 23 (sample + 5) | rows=23; flash=True | Pass |
| US1-04 | Empty company | red message: 'Company is required.'; nothing saved | errors=['Company is required.']; rows 23->23 | Pass |
| US1-05 | Empty role | red message: 'Role is required.'; nothing saved | errors=['Role is required.']; rows 23->23 | Pass |
| US1-06 | Company only spaces | red message: 'Company is required.'; nothing saved | errors=['Company is required.']; rows 23->23 | Pass |
| US1-07 | Bad link (no http) | red message: 'Link must start with http:// or https://.'; nothing saved | errors=['Link must start with http:// or https://.']; rows 23->23 | Pass |
| US1-08 | Future applied date (today + 2) | red message: 'Applied date cannot be more than 1 day in the future.'; nothing saved | errors=['Applied date cannot be more than 1 day in the future.']; rows 23->23 | Pass |
| US1-09 | Follow-up before applied date | red message: 'Follow-up date must be on or after the applied date.'; nothing saved | errors=['Follow-up date must be on or after the applied date.']; rows 23->23 | Pass |
| US1-10 | Job description 20,001 characters | red message: 'Job description is too long (20,001 characters, limit 20,000).'; nothing saved | errors=['Job description is too long (20,001 characters, limit 20,000).']; rows 23->23 | Pass |
| US1-11 | Boundary: 20,000 characters and applied date tomorrow are accepted | saved (rows +1), no red message | rows 23->24; errors=[] | Pass |
| US1-12 | Injection text in company and role is stored exactly and does not break the app | saved; text read back exactly; applications table still exists | rows 24->25; stored=('<script>alert(1)</script>', "x'); DROP TABLE applications;--"); errors=[] | Pass |
| US2-01 | Move sample app #12 Applied -> Screening, read history | flash 'Status changed to Screening.'; history newest first: Screening row on today, then the (added) row | flash=True; history=[('2026-12-05', 'Applied', 'Screening'), ('2026-11-21', '(added)', 'Applied')] | Pass |
| US2-02 | Move sample app #17 Saved -> Applied (applied today, follow-up +7) | Applied date 2026-12-05, follow-up 2026-12-12 | applied=2026-12-05, follow up=2026-12-12, status=Applied | Pass |
| US2-03 | Rejected is final: no move offered | caption 'This status is final.' and no Move-to control | final text=True; move_to widgets=[] | Pass |
| US2-04a | Move-to list for a Saved application (sample #18) offers only allowed next statuses | Applied, Withdrawn only; 'Offer' not offered | Move-to options=['Applied', 'Withdrawn'] | Pass |
| US2-04b-UI | Forcing 'Offer' into the Move-to control (not reachable in a browser) | refused, status unchanged | AppTest refused forced value: ValueError: 'Offer' is not in list (note: a browser cannot send a value outside the list; the refusal below is the logic check) | Pass |
| US2-04c | Every allowed move succeeds; every other move is refused with 'Cannot move ...' and no history row | 22 allowed moves succeed; all other pairs refused | allowed ok=22/22; invalid refused=34/34; problems=[] (note: logic-level check through jobs.applications, not the screen) | Pass |
| US3-01 | Follow-ups page: overdue (oldest first, days) and due today (sample rows) | Overdue sample rows: 7,5,3,3 days, oldest first; Due today: Sampel Supply Chain | overdue sample=[('Contoh Medical Devices', 7), ('Rekaan Retail Insights', 5), ('Rekaan Energy Data', 3), ('Example Finance Hub', 3)]; UAT overdue=[('UAT Overdue Co', 13), ('UAT Full Co', 2)]; due today=['Sampel Supply... | Pass |
| US3-02 | Mark done on #12 (Contoh Medical Devices) | flash 'Marked as followed up'; follow-up cleared; note 'Followed up on 2026-12-05' added; sample overdue 4 -> 3 | notes='Followed up on 2026-12-05'; follow=None; sample overdue now=3; total overdue=5; sidebar=['Follow-ups: **5 overdue**'] | Pass |
| US3-03 | Postpone #7 by 3 days from today | flash 'Follow-up moved to 2026-12-08.'; #7 leaves the overdue list (total overdue 5 -> 4, sidebar 4 overdue) | flash=True; total overdue=4; sidebar=['Follow-ups: **4 overdue**'] | Pass |
| US3-04 | Postpone by 0 days | red: 'Postpone by a whole number of days from 1 to 30.'; follow-up stays 2026-12-02 | box value after rerun=7; errors=[]; follow-up now=2026-12-12 | Fail |
| US3-05 | Postpone by 31 days | red: 'Postpone by a whole number of days from 1 to 30.'; follow-up stays 2026-12-02 | box value after rerun=7; errors=[]; follow-up now=2026-12-12 | Fail |
| US3-06 | Postpone by 30 days (boundary, accepted) | follow-up 2027-01-04; flash shown | flash=True; follow-up=2027-01-04 | Pass |
| US3-07 | Postpone with text (abc) | rejected: the number box takes digits only | AppTest refused: TypeError: must be real number, not str (note: AppTest-level; the browser number box is not tested here) | Pass |
| US4-00 | Match page opens with sample resume saved | resume list shows 'Demo resume (made up)' | resume options=['Demo resume (made up)'] | Pass |
| US4-01 | Compare sample app #1 (Contoh Pharma) with the demo resume | Matched: Power BI, SQL, Python, pandas, scikit-learn, Purchase-to-pay, Invoice matching (each with resume and job line); missing: none; negated: Tableau; ove... | matched=['Invoice matching', 'Power BI', 'Purchase-to-pay', 'Python', 'SQL', 'pandas', 'scikit-learn']; missing=[]; negated=['Tableau']; overlap=['**Rough text overlap: 33%**']; caption=True | Pass |
| US4-02 | Negated skill in the job text is not required (sample app #6: 'No SQL experience needed') | SQL in neither the matched nor the missing list | matched=['Accounts payable', 'Invoice matching', 'Excel', 'Purchase-to-pay']; missing=[] | Pass |
| US4-03 | Short-name skill R in the job text ('Python or R required'), sample app #8 | R shown as missing (resume has no R); R not matched inside other words | matched=['Statistics', 'Python']; missing=['Machine learning', 'R', 'Azure'] | Pass |
| US4-04 | Compare an application with no job description | warning: 'This application has no job description. Add the job text to the application first.' | warnings=['This application has no job description. Add the job text to the application first.', 'Use sample files only. This demo shares a public server.'] | Pass |
| US4-05 | Job text with no dictionary skill | info 'No skills from the dictionary were found in this job text'; no 0% result shown | infos=['No skills from the dictionary were found in this job text', 'Demo mode: made-up sample data. Changes last for this browser session only.']; overlap shown=False | Pass |
| US4-06 | Pasted resume under 50 characters | red: 'The pasted text is too short (under 50 characters). Paste the whole resume.' | errors=['The pasted text is too short (under 50 characters). Paste the whole resume.'] | Pass |
| US4-07 | Pasted resume empty (spaces only) | red: 'Paste your resume text first.' | errors=['Paste your resume text first.'] | Pass |
| US4-08 | Duplicate version name | red: 'A resume named 'Demo resume (made up)' already exists...' | errors=["A resume named 'Demo resume (made up)' already exists. Choose another version name."] | Pass |
| US4-09 | Save a resume with no dictionary skill (pasted, over 50 characters) | 'Resume saved.' | flash=True; errors=[] | Pass |
| US4-10 | Compare against a resume with no dictionary skill | info 'No skills from the dictionary were found in this resume, so every required skill is shown as missing.'; no matched skills | infos=['No skills from the dictionary were found in this resume, so every required skill is shown as missing.', 'Demo mode: made-up sample data. Changes last for this browser session only.']; missing count=7; overlap... | Pass |
| US4-11 | Rough text overlap: identical text 100%, unrelated text under 20% | identical = 100%; unrelated < 20% | identical=1.00; unrelated=0.00 | Pass |
| US4-12 | Comparison time, about 2,000-word posting vs resume (NFR1 target under 5 s) | under 5 seconds, no network | 0.051 s for 640 job words; matched=9 | Pass |
| US6-01 | Dashboard totals equal an independent calculation from the sample CSV and moves | Response rate=9 of 16 (56%); Interview rate=4 of 16 (25%); Median days to reply=8; Ended as Rejected=5; Ended as Withdrawn=1; Ended as No reply=2 | Response rate=9 of 16 (56%); Interview rate=4 of 16 (25%); Median days to reply=8; Ended as Rejected=5; Ended as Withdrawn=1; Ended as No reply=2 | Pass |
| US6-02 | Funnel bars equal the independent counts (Applied, Screening, Interview, Offer) | {'Applied': 16, 'Screening': 6, 'Interview': 4, 'Offer': 1} | {'Applied': 16, 'Screening': 6, 'Interview': 4, 'Offer': 1} | Pass |
| US6-03 | Response and interview rates by source, with counts, percent only for groups of 10+ | LinkedIn: 5 of 10 (50%) / 2 of 10 (20%); Company site: 2 of 2 / 2 of 2; Referral: 1 of 2 / 0 of 2; Agency: 0 of 1 / 0 of 1; Job board: 1 of 1 / 0 of 1 | LinkedIn: 5 of 10 (50%) / 2 of 10 (20%); Company site: 2 of 2 / 2 of 2; Referral: 1 of 2 / 0 of 2; Agency: 0 of 1 / 0 of 1; Job board: 1 of 1 / 0 of 1 | Pass |
| US6-04 | Small groups show counts and the 'Too few applications for a percentage' note | Company site (2 applied) and Referral (2 applied) show no percent and the note | notes={'Agency': 'Too few applications for a percentage', 'Company site': 'Too few applications for a percentage', 'Job board': 'Too few applications for a percentage', 'LinkedIn': '', 'Referral': 'Too few application... | Pass |
| US6-05 | Rates by month of applied date: 2026-10, 2026-11, 2026-12 | months ['2026-10', '2026-11', '2026-12'] | months ['2026-10', '2026-11', '2026-12'] | Pass |
| US6-06 | Applications per week (Monday starts, empty weeks 0) | 2026-10-12=3; 2026-10-19=2; 2026-10-26=2; 2026-11-02=2; 2026-11-09=2; 2026-11-16=2; 2026-11-23=2; 2026-11-30=1 | chart x/y=[('2026-10-12', 3), ('2026-10-19', 2), ('2026-10-26', 2), ('2026-11-02', 2), ('2026-11-09', 2), ('2026-11-16', 2), ('2026-11-23', 2), ('2026-11-30', 1)] | Pass |
| US8-01 | Settings: AI suggestions shown as Off, switch disabled | 'AI: Off' and the switch cannot be turned on | AI off text=True; toggle disabled=True; value=False | Pass |
| US7-01 | Export: two download buttons on Settings | 'Download applications (CSV)' and 'Download status history (CSV)' | download buttons=['Download applications (CSV)', 'Download status history (CSV)', 'Download the CSV template'] | Pass |
| US7-02 | Export row counts equal the database rows; BOM-prefixed UTF-8 | applications 18 rows, history 36 rows | applications file data rows=18, history data rows=36, header=['id', 'company', 'role', 'location']... | Pass |
| US7-03 | Company '=HYPERLINK(...)' then export | saved; exported cell starts with an apostrophe and is inert text | saved=True; exported cell='\'=HYPERLINK("http://x","y")' | Pass |
| US7-04 | Delete with wrong confirmation word 'delete' (lower case) | red: 'Nothing was deleted. Type DELETE in capital letters to confirm.'; data unchanged | errors=['Nothing was deleted. Type DELETE in capital letters to confirm.']; rows 19->19 | Pass |
| US7-05 | Delete with empty confirmation box | same message as above; data unchanged | errors=['Nothing was deleted. Type DELETE in capital letters to confirm.'] | Pass |
| US7-06 | Delete with DELETE confirmed | flash 'All data deleted.'; no applications; empty-state message | flash=True; applications left=0; info=['No applications yet, add one or load the sample', 'Demo mode: made-up sample data. Changes last for this browser session only.'] | Pass |
| US1-13 | Empty register message (after delete) | 'No applications yet, add one or load the sample' | info=['No applications yet, add one or load the sample', 'Demo mode: made-up sample data. Changes last for this browser session only.'] | Pass |
| US8-02 | Restart (new session) restores the sample | 18 rows again | rows=18 | Pass |
| US8-03 | Sample files unchanged after all demo edits | same SHA-256 for data/sample/* before and after | identical | Pass |
| US8-04 | Demo notice on the upload pages (Match and Settings import) | 'Use sample files only. This demo shares a public server.' on both pages | Match=True; Settings=True | Pass |
| US8-05 | No outbound network call during the demo run (sockets blocked) | 0 connection attempts | 0 attempts [] | Pass |
| LOC-00 | Local mode opens on an empty file (JOBS_DB_PATH set, DEMO_MODE=0) | no error; sidebar says Local mode; no sample rows | errors=[]; local text=True; info=['No applications yet, add one or load the sample'] | Pass |
| LOC-01 | Empty register message promises 'load the sample'; is there a load-sample control? | a way to load the sample, or no promise of one | message=['No applications yet, add one or load the sample']; buttons=['Save application'] (note: the message promises a sample load, but local mode has no such control) | Fail |
| LOC-02 | Dashboard with zero applications | 'No applications yet'; no error | info=['No applications yet']; errors=[] | Pass |
| LOC-03 | Follow-ups page with nothing due (out of order) | 'Nothing to follow up today.' | info=['Nothing to follow up today.'] | Pass |
| LOC-04 | Match page with no applications and no resume | 'No applications yet. Add one on the Applications page.' | info=['No applications yet. Add one on the Applications page.'] | Pass |
| LOC-05 | Import button before a file is chosen | Import button disabled | Import disabled=True | Pass |
| LOC-06 | Export buttons on an empty register (out of order) | both export buttons present | download buttons=['Download applications (CSV)', 'Download status history (CSV)', 'Download the CSV template'] | Pass |
| US1-L1 | Quick path (company, role, source, status, Save) in local mode | 'Saved application #1.'; one row in the file | flash=True; file rows=1 | Pass |
| US1-L3 | Five applications logged (local file) | 5 rows in the file and 5 in the table | file rows=5; table rows=5 | Pass |
| US1-L4 | Typed dates kept; blank follow-up after Applied set to applied + 7 days | Full 2026-11-20 / 2026-12-01 (typed); Due 2026-11-28 / 2026-12-05; Old 2026-10-01 / 2026-10-08 | Full=[('2026-11-20', '2026-12-01')]; Due=[('2026-11-28', '2026-12-05')]; Old=[('2026-10-01', '2026-10-08')] | Pass |
| US1-L5 | Bad adds in local mode: empty company, bad link, future applied date | three red messages; file rows unchanged | errors=['Company is required.', 'Link must start with http:// or https://.', 'Applied date cannot be more than 1 day in the future.']; file rows 5->5 | Pass |
| US2-L1 | Update two applications; history newest first | Full: Screening; Saved: Applied, applied and follow-up dated today, follow-up 2026-12-12; history newest first | Full status=Screening; Saved=Applied, applied=2026-12-05, follow=2026-12-12; history(Saved)=[('2026-12-05', 'Saved', 'Applied'), ('2026-12-05', '(added)', 'Saved')] | Pass |
| US2-L2 | Edit: follow-up before applied date is refused, nothing saved | red 'Follow-up date must be on or after the applied date.'; file unchanged | errors=['Follow-up date must be on or after the applied date.']; file row=('2026-10-08', '') | Pass |
| US2-L3 | Edit: valid change saved | 'Changes saved.'; location and follow-up stored | flash=True; row=('2026-10-09', 'Shah Alam') | Pass |
| US3-L1 | Follow-ups: overdue (with days, oldest first) and due today | Overdue: Contoh Old (oldest follow-up, 2026-10-09 = 57 days) then Contoh Full (2026-12-01 = 4 days); Due today: Contoh Due | overdue=[('Contoh Old Co', 57), ('Contoh Full Co', 4)]; due today=['Contoh Due Co'] | Pass |
| US3-L2 | Sidebar count on the Follow-ups page | Follow-ups: **2 overdue** | sidebar=['Follow-ups: **2 overdue**'] | Pass |
| US3-L3 | Mark done, saved to the file | note 'Followed up on 2026-12-05' added; follow-up cleared; sidebar 1 overdue | notes='Followed up on 2026-12-05'; follow=None; sidebar=['Follow-ups: **1 overdue**'] | Pass |
| US3-L4 | Postpone the due-today item by 1 day | flash 'Follow-up moved to 2026-12-06.'; stored 2026-12-06 | flash=True; stored=2026-12-06 | Pass |
| LOC-R1 | New browser session after changes shows the saved data | 5 rows in the table | rows=5 | Pass |
| US4-L0 | Compare with no resume saved (out of order) | 'No resume saved yet. Add a resume first.' | info=['No resume saved yet. Add a resume first.']; application picker shown=False | Pass |
| US4-L1 | DOCX resume (valid) | 'Resume saved.' | errors=[]; saved=True; resumes 0->1 | Pass |
| US4-L2 | PDF resume with a text layer (valid) | 'Resume saved.' | errors=[]; saved=True; resumes 1->2 | Pass |
| US4-L3 | Scanned PDF (no text layer) | red 'No text found, this may be a scanned image. Paste the text instead.'; nothing saved | errors=['No text found, this may be a scanned image. Paste the text instead.']; saved=False; resumes 2->2 | Pass |
| US4-L4 | Fake PDF (plain text named .pdf) | red 'This PDF is damaged and cannot be read.'; nothing saved | errors=['This PDF is damaged and cannot be read.']; saved=False; resumes 2->2 | Pass |
| US4-L5 | Renamed .exe saved as .pdf | red 'The file content does not match its .pdf extension.'; nothing saved | errors=['The file content does not match its .pdf extension. It may be a different type of file that was renamed.']; saved=False; resumes 2->2 | Pass |
| US4-L6 | Empty PDF file | red 'The file is empty.'; nothing saved | errors=['The file is empty.']; saved=False; resumes 2->2 | Pass |
| US4-L7 | Wrong extension (.txt) | red 'Only .pdf and .docx files can be read.'; nothing saved | errors=[]; saved=False; resumes 2->2; page exception (Streamlit uploader): Invalid file extension: `.txt`. Allowed: ['.pdf', '.docx'] (note: AppTest-level; browser behaviour with the file picker not verified) | Fail |
| US4-L8 | PDF over 5 MB | red 'The file is larger than 5 MB.'; nothing saved | errors=['The file is larger than 5 MB. Upload a smaller file.']; saved=False; resumes 2->2 | Pass |
| US4-L9 | Password-protected DOCX (Word OLE container) | red 'This Word file is password-protected or in the old .doc format.'; nothing saved | errors=['This Word file is password-protected or in the old .doc format. Remove the password or save it as .docx, or paste the text instead.']; saved=False; resumes 2->2 | Pass |
| US4-L10 | Corrupt DOCX | red 'This Word file is damaged and cannot be read.'; nothing saved | errors=['This Word file is damaged and cannot be read.']; saved=False; resumes 2->2 | Pass |
| US4-L11 | Pasted resume under 50 characters | red 'The pasted text is too short (under 50 characters).'; nothing saved | errors=['The pasted text is too short (under 50 characters). Paste the whole resume.']; resumes 2->2 | Pass |
| US4-L12 | Pasted resume empty (spaces only) | red 'Paste your resume text first.'; nothing saved | errors=['Paste your resume text first.']; resumes 2->2 | Pass |
| US4-L13 | No version name | red 'Give the resume a version name'; nothing saved | errors=["Give the resume a version name, for example 'Analyst v1'."]; resumes 2->2 | Pass |
| US4-L14 | Duplicate version name with a file | red 'already exists'; nothing saved | errors=["A resume named 'Analyst PDF' already exists. Choose another version name."] | Pass |
| US4-L15 | File and pasted text both given: the file is used, the pasted text ignored | 'Resume saved.' (the 5-character paste alone would fail) | saved=True; errors=[] | Pass |
| US4-L16 | Compare Contoh Full Co (job: Power BI, SQL, Excel) with the PDF resume | matched includes Power BI, SQL, Excel; overlap line last; a match_results row saved | matched=['Power BI', 'SQL', 'Excel']; missing=None; overlap=['**Rough text overlap: 37%**']; match_results=1 | Pass |
| US4-L17 | Compare an application with no job description | warning 'This application has no job description. Add the job text to the application first.' | warnings=['This application has no job description. Add the job text to the application first.'] | Pass |
| US6-L1 | Dashboard, five applications: counts, percent withheld, median | Response 1 of 5; Interview 0 of 5; Median 15 (applied 2026-11-20, Screening 2026-12-05); note 'Too few applications for a percentage' | {'Response rate': '1 of 5', 'Interview rate': '0 of 5', 'Median days to reply': '15'}; note shown=True; funnel Applied=see table | Pass |
| US6-L2 | Rates by month with counts | 2026-10 '0 of 1'; 2026-11 '1 of 2'; 2026-12 '0 of 2' | 2026-10=0 of 1; 2026-11=1 of 2; 2026-12=0 of 2 | Pass |
| US7-I1 | Empty CSV file | red message with 'The file is empty.'; nothing saved | errors=['The file is empty.']; rows 5->5 | Pass |
| US7-I2 | Header-only CSV | red message with 'The file has a header row but no data rows.'; nothing saved | errors=['The file has a header row but no data rows.']; rows 5->5 | Pass |
| US7-I3 | Wrong file type (.txt holding CSV text) | red message with 'is not a .csv file'; nothing saved | errors=[]; rows 5->5; page exception (uploader): Invalid file extension: `.txt`. Allowed: ['.csv'] (note: AppTest-level; the file picker's own type filter fires first; browser not verified) | Fail |
| US7-I4 | Renamed binary (PNG saved as .csv) | red message with 'contains binary data'; nothing saved | errors=['The file does not look like a text CSV (it contains binary data).']; rows 5->5 | Pass |
| US7-I5 | Wrong columns (no role column) | red message with 'missing these columns: role'; nothing saved | errors=['The file is missing these columns: role. Download the template to see the expected columns.']; rows 5->5 | Pass |
| US7-I6 | Semicolon-separated file (common in Excel with some regional settings) | red message with 'missing these columns'; nothing saved | errors=['The file is missing these columns: company, role, status. Download the template to see the expected columns.']; rows 5->5 | Pass |
| US7-I7 | CSV over 5 MB (5.2 MB file) | red 'over the 5 MB limit'; nothing saved | errors=['The file is over the 5 MB limit (5.00 MB).'] | Pass |
| US7-I8 | CSV with good and bad rows (14 data rows) | 4 imported, 10 rejected (1 duplicate); every rejected row listed with row number and reason; 4 + 10 = 14 | flash=['success: Import finished: 4 imported, 10 rejected.']; caption=['caption: Last import: 14 data rows, 4 imported, 10 rejected (1 of them duplicates).']; new rows=4 | Pass |
| US7-I9 | Each bad row gives a plain reason | row 3 company; row 4 real date; row 5 status; row 6 link; row 7 duplicate; row 8 value count; row 9 future date; row 10 follow-up order; row 14 status requir... | 3: Company is required.; 4: Applied date must be a real date like 2026-12-05 o; 5: Unknown status 'Interviewing'. Choose one of: Save; 6: Link must start with http:// or https://.; 7: Duplicate: an application with th... | Pass |
| US7-I10 | Odd dates in import: 05/12/2026 and 12/05/2026 | 05/12/2026 read as 2026-12-05 (day first); 12/05/2026 read as 2026-05-12 (day first, a US-style date would be wrong) | [('CSV Day First', '2026-12-05', 'Applied'), ('CSV Ambiguous', '2026-05-12', 'Applied')] | Pass |
| US7-I11 | Windows (cp1252) file with an extra column and a non-ASCII name | imported; 'Columns ignored: priority' shown; 'Café Co' kept | flash=True; ['caption: Columns ignored: priority']; stored=[('Café Co',)] | Pass |
| US7-F1 | Saved: company '=HYPERLINK(...)' and '-Acme Trading' (with their dates) | both saved | flash=True; file rows=12 | Pass |
| US7-E1 | Export: row counts equal the file; company text starting = or - is escaped with an apostrophe | 12 application rows; history rows = 14; apostrophe in front of formula text | application rows=12; history rows=14; formula cell=['\'=HYPERLINK("http://x","y")']; dash cell=["'-Acme Trading"] | Pass |
| US7-E2 | Export, then re-import into an empty file: same applications, nothing rejected | 12 applications with identical field values; 0 rejected | imported=12; rejected=0; identical=True | Pass |
| US9-01 | Daily script writes followups-2026-12-05.txt; its items equal the Follow-ups page | exit 0; same companies as the page: ['-Acme Trading', 'CSV Good One', 'Contoh Full Co'] | exit=0; file items=['-Acme Trading', 'CSV Good One', 'Contoh Full Co']; page items=['-Acme Trading', 'CSV Good One', 'Contoh Full Co'] | Pass |
| US9-02 | Running again the same day replaces that day's file (no duplicates, no error) | exit 0; one file for the day; same text | exit=0; files=['followups-2026-12-05.txt', 'nodue', 'plain-python']; same text=True | Pass |
| US9-03 | Missing database | message, exit code 1, no file or folder written | exit=1; stderr='Error: No database found at <temp folder>\\nope\\missing.db. Open the app in loca'; folder created=False | Pass |
| US9-04 | File that is not a SQLite database | message, exit code 1 | exit=1; stderr='Error: Cannot read the database at <temp folder>\\local\\not-a-db.db (file is not a databas' | Pass |
| US9-05 | Nothing due: the file says so | 'No follow-ups due today' | exit=0; text='Follow-ups for 2026-12-05\n\nNo follow-ups due today' | Pass |
| US9-06 | User-guide command `python scripts/followups_daily.py` with plain `python` on PATH | runs and writes the file (docs name no interpreter for this command) | exit=0; interpreter on PATH=Python 3.12.14; stderr='' | Pass |
| US6-L3 | Dashboard with exactly one application (applied, no reply) | 0 of 1 and 0 of 1 (counts only), median 'not enough data', 'Too few applications' note, no crash | {'Response rate': '0 of 1', 'Interview rate': '0 of 1', 'Median days to reply': 'not enough data'}; errors=[]; note=True | Pass |
| US7-D1 | Delete with lower-case 'delete' | red 'Nothing was deleted...'; every table unchanged | errors=['Nothing was deleted. Type DELETE in capital letters to confirm.']; unchanged=True | Pass |
| US7-D2 | Delete with 'DELETE ' (trailing space) | refused with the capital-letters message | errors=['Nothing was deleted. Type DELETE in capital letters to confirm.']; applications=12 | Pass |
| US7-D3 | Delete with DELETE: every table empty, file kept | applications, status_history, resumes, match_results, ai_log all 0 | counts={'applications': 0, 'status_history': 0, 'resumes': 0, 'match_results': 0, 'ai_log': 0}; flash=True | Pass |
| US7-D4 | After delete, the register shows the empty-state message | 'No applications yet, add one or load the sample' | info=['No applications yet, add one or load the sample'] | Pass |
| LOC-NET | No outbound network call during the local run (sockets blocked) | 0 non-loopback connection attempts | 0 attempts [] | Pass |
| NFR1-a | Comparison (compare step) with a ~2,000-word posting and a 3x resume | under 5 seconds | 0.123 s for 2040 job words; matched=9; missing=1 | Pass |
| NFR1-b | Compare button on the Match page (AppTest run incl. page rebuild) | under 5 seconds (AppTest timing, not a browser timing) | 0.143 s; exceptions=[] | Pass |

The five Fail rows: US3-04 and US3-05 (AppTest's number box refused 0 and 31 and kept 7, so
the postpone ran with 7 days), US4-L7 and US7-I3 (Streamlit's uploader refused the `.txt` file
before the app's own check, so the app's message was not shown), and LOC-01 (the empty-register
message promised a load-sample control that local mode does not have). Only LOC-01 was an app
fault; the others are recorded under "Document only" below.

### Not run

- The AI screens (US5, AC31 and AC33-AC39 on the page): not on `main` at the time. See the next
  section.
- A real browser: the file picker and the number box were checked through `AppTest` only.
- A human timing of the quick path: the AppTest run takes well under a second, which says
  nothing about a person. The under-1-minute target is checked in the real UAT.

### Confusing points and what was done

Fixed in issue #11 (commit "Fix the pre-UAT dry-run findings (#11)"):

1. **Empty register promised "load the sample"** (LOC-01) but local mode has no such control.
   Now local mode says "No applications yet. Add one above or import a CSV on Settings." and
   the demo says to reload the page to get the sample data back.
2. **"over the 5 MB limit (5.00 MB)"** for a file just over the limit (US7-I7) read as a
   contradiction. The test file was 5 MB (5 x 1024 x 1024 bytes) plus ten rows, about 5.24
   million bytes, hence the persona's "5.2 MB". The size is now in the same unit as the limit
   and rounded up ("5.01 MB").
3. **A semicolon-separated CSV said columns were missing** (US7-I6). It now says "This file
   seems to use semicolons (;) between values. Save it as comma-separated CSV and try again."
4. **`DELETE ` with a trailing space** was refused with "Type DELETE in capital letters"
   (US7-D2), which the user had done. The exact-match rule stays (AC26); the message is now
   "Nothing was deleted. Type exactly DELETE (capital letters, no spaces) to confirm."
5. **Day-first dates in CSV import** (US7-I10) were not stated on the page. The import section
   and the template button now say "Dates: YYYY-MM-DD, or DD/MM/YYYY (day first)."
6. **Import button disabled with no reason** (LOC-05). A caption now says "Choose a CSV file to
   enable Import." until a file is chosen.
7. **Apostrophe in front of exported text starting with `=` or `-`** (US7-E1, US7-F1). Correct by
   design (formula escaping, AC24); the user guide's Export step now explains it.
8. **The README did not say how to run the daily script** (US9-06). It now gives the command
   with the venv's Python, where the file is written and `--output-dir`.

Document only (no code change), in `docs/limitations.md` and `docs/user-guide.md`:

- **Postpone by 0, 31 or text** (US3-04, US3-05, US3-07): the number box allows only 1-30 in the
  browser; the app's logic also refuses out-of-range values (AC8 logic tests).
- **Wrong file extension** (US4-L7, US7-I3): Streamlit's uploader refuses it with its own message
  ("Invalid file extension ... Allowed: ...") before the app's check; the app's own check still
  guards the logic and is tested.
- **Rough text overlap shown when the resume matches no dictionary skill** (US4-10): it compares
  words, not skills, and AC16 places it after the evidence. Fine as is.

Setup notes, not app faults: S-02 (venv made with `uv` has no `pip`; the README's venv does) and
S-06 (stale test count in `docs/testing.md`, fixed in the docs pass).

## Pre-UAT dry run (AI), US5

**AI persona run, not real UAT and not a sign-off.** The same AI end-user persona walked through
the AI screens (US5) after they were merged.

Run 2026-12-05 on `main` at `b75faea`. The AI provider was a **fake** in this run (local mode with
a made-up key and `ai.call_model` replaced; demo mode with no key): it tests the app's checks and
screens, not the model. No real AI service was called.

Result: **22 Pass, 1 Partial, 1 not run**; setup S-1 Fail (venv made with `uv` has no `pip`, a
setup artifact as above) and S-4 Fail (documentation contradiction about `.env`, fixed below).

| Group (rows U5-01 to U5-29) | ACs | Result |
|---|---|---|
| Demo shows the saved example, labelled, provider never called | AC39 | Pass |
| Kept and dropped counts, labels, Accept and Reject, copy box | AC35, AC37 | Pass |
| Settings switch: no key, key but switch off, key and switch on | AC31 | Pass |
| Redaction counts and the exact preview text | AC32, AC33 | Pass |
| Cancel gives 0 calls; Send gives 1 call equal to the preview | AC33 | Pass |
| Invented quote, invented skill and invented "10 years" are dropped | AC35 | Pass |
| Invalid JSON, wrong schema and "no evidence" replies give plain messages | AC34 | Pass |
| Error messages on the page | AC34 | Pass |
| Error mapping, timeout and retry inside the SDK (U5-19) | AC34 | Partial: not exercised in the dry run; covered by unit tests with a mocked provider (`test_ai.py`) and checked by the main session against the real SDK with a mocked HTTP transport |
| Injection stays inside the markers; a reply that obeys it is dropped | AC36 | Pass |
| `<<<` or `>>>` typed into the preview is refused | AC33 | Pass |
| The key is never shown or stored | AC31 | Pass |
| One `ai_log` row per call, no text | AC38 | Pass |
| 40,000-character limit | AC34 input checks | Pass |
| Application with no job text | AC17 | Pass |
| Optional package missing gives its message | AC31 | Pass |
| U5-29 | | Not run |

### Confusing points and what was done

Fixed in commit "Fix the AI-screen dry-run findings (US5)":

1. **S-4: the README and `docs/deployment.md` said the app does not load `.env`**, but the app
   reads `ANTHROPIC_API_KEY` from the environment or `.env`. Every doc now says: `DEMO_MODE` and
   `JOBS_DB_PATH` come from the shell environment; `ANTHROPIC_API_KEY` may be in the environment
   or in `.env` (git-ignored).
2. **Match page with no key said only "No API key found".** A line under it now says how to turn
   AI on (key in `.env` or the environment, local mode, the switch in Settings).
3. **Dropped suggestions were only counted.** A "Dropped suggestions" expander now lists each one
   with its quoted line, the suggested text and what was not found (the skill, the number or the
   quote). They are still never offered for Accept.
4. **When every suggestion was dropped** the page showed only counts. It now says "All
   suggestions were dropped by the checks, so none is shown."
5. **Key rejected** pointed only at `.env`. Now: "The API key was rejected. Check
   ANTHROPIC_API_KEY in your environment or .env file."
6. **Package missing was found only after Send.** Settings now warns next to the switch when a
   key is found but the optional `anthropic` package is not installed.
7. **The 40,000-character limit was not stated before Send.** The AI section now states it, the
   preview shows the current count of each box, and the refusal gives the actual count.
