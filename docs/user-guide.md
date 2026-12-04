# User guide

Plain steps for each page. This version of the guide has no screenshots.

Start the app with `streamlit run app.py` (setup in the README). Pick a page in the sidebar on
the left. The sidebar also shows **Follow-ups: N overdue** on every page: any number above 0
means open the Follow-ups page today.

In the demo the data is made up, and anything you change lasts only for your browser session.
Use sample files only.

## Applications

**Add an application (quick path, under a minute)**

1. Type the **Company** and **Role**.
2. Choose the **Source** (where you found the job) and the **Status** (Applied by default).
3. Click **Save application**.

For more, open **More details (optional)**: location, link (must start with `http://` or
`https://`), job description (paste the posting, up to 20,000 characters, needed for the Match
page), applied date, follow-up date and notes. If something is wrong, a red message names the
field and nothing is saved.

When you save with status Applied, the applied date is today unless you typed one, and the
follow-up date is 7 days later unless you typed one.

**Find an application.** Under **All applications**, filter by status or source, or type part of
the company or role in **Search**. With no applications at all, the page says "No applications
yet. Add one above or import a CSV on Settings." (in the demo: reload the page to get the sample
data back).

**Open, move and edit.** Pick it in **Open an application**.

- **Move to** lists only the statuses allowed from the current one. Choose one and click
  **Change status**. Moving to Applied sets the follow-up date; moving to Offer, Rejected or
  Withdrawn clears it. Rejected and Withdrawn are final.
- **Edit this application** changes any field except the status. Click **Save changes**.
- **Status history** lists every change, newest first. A long gap since the last change means
  follow up or close the application.

## Follow-ups

Lists applications in Applied, Screening or Interview whose follow-up date has come.

- **Overdue** shows how many days late each one is; **Due today** shows today's.
- Pick one under **Act on a follow-up**, then:
  - **Mark done** after you have followed up: the follow-up date is cleared and "Followed up on
    <date>" is added to the notes.
  - **Postpone** by 1 to 30 days from today. The number box accepts only whole numbers from 1 to
    30; the app also refuses any other value.
- No answer after following up? Move the application to No reply or Withdrawn on the
  Applications page.

## Match

Compares one resume with one application's job description, skill by skill.

**Add a resume** (opens by itself when none is saved)

1. Type a **Version name**, for example "Analyst v2". Each name can be used once.
2. Upload a `.pdf` or `.docx` file (5 MB at most), or paste the resume text (at least 50
   characters). If a file is chosen, the pasted text is ignored. The file picker accepts only
   `.pdf` and `.docx`; another type is refused with "Invalid file extension ... Allowed: ..."
3. Click **Save resume**. A scanned PDF has no text: paste the text instead.

**Compare**

1. Choose the **Application** and the **Resume**, then click **Compare**.
2. Read the evidence first:
   - **Matched skills**: the skill, the resume line that shows it and the job line that asks
     for it. Put these lines first in your application.
   - **Missing skills**: the job line that asks for each one. Add a skill to your resume only if
     it is true.
   - **Mentioned but negated**: resume lines such as "No experience in Tableau". Check that your
     resume says what you mean.
3. **Rough text overlap** comes last. It is not a hiring score and says nothing about your
   chances. It is shown even when your resume has no skill from the dictionary, because it only
   compares the words of the two texts.

If the job has no description, or no skill from the dictionary is found in it, a message says so.

**AI wording suggestions (optional)**

Below the comparison. AI is off unless you run the app locally with your own key (see
`docs/deployment.md`) and turn it on in Settings. Otherwise this section shows a saved example,
labelled "Example output (saved, not a live AI call)", so you can see what it does; nothing is
sent anywhere. With no key, the section says "No API key found" and how to turn AI on.

With AI on:

1. Click **Prepare the text to send**. Contact details and ID numbers are replaced with
   `[EMAIL]`, `[PHONE]`, `[ADDRESS]`, `[ID]` or `[LINK]`, and a table shows how many of each
   were removed from the resume and the job text.
2. Read both boxes. They hold **exactly** the text that will be sent. Names of people and
   employers are **not** removed: edit out anything you do not want to send. Each text can be
   up to 40,000 characters; the count under the boxes shows how long each one is now.
3. Tick **I have checked this text and want to send it**, then click **Send to AI**. Click
   **Cancel** to send nothing.
4. Each suggestion is labelled "AI suggestion, can be wrong, check every line" and shows your
   line, the suggested wording and the reason. Suggestions that quote a line not in your resume,
   or add a skill or a number that the line does not have, are dropped, and the page says how
   many and why. Open **Dropped suggestions** to see each one with what was not found in your
   line. Dropped suggestions cannot be accepted. If every suggestion was dropped, the page says
   so.
5. Click **Accept** only if the suggestion is true about you; otherwise **Reject**. Accepted text
   goes to the **Copy box**; copy it into your own resume. The app never changes your saved
   resume or applications.

If something goes wrong (no connection, the service is busy, the key is rejected, the reply
cannot be read), a plain message says so and the rest of the page keeps working. Click **Start
again** to prepare a new request.

## Dashboard

- **Funnel**: how many applications ever reached Applied, Screening, Interview and Offer, and how
  many ended as Rejected, Withdrawn or No reply. Many applied but few Screening: improve the
  resume or the roles you target.
- **Applications per week** by applied date; empty weeks show 0.
- **Response and interview rates** in total, by source and by month, written as counts ("5 of
  10"). A percentage appears only for a group of 10 or more applications; smaller groups say "Too
  few applications for a percentage".
- **Median days to reply**: use it to choose how long to wait before following up.

## Settings

- **AI suggestions (optional)**: Off by default. The switch works only when the app runs locally
  and finds your own `ANTHROPIC_API_KEY` (in the environment or in `.env`); otherwise it is
  disabled with "No API key found" (or, in the demo, a note that the demo never calls an AI
  service). If the key is found but the optional package is not installed, a warning says so
  next to the switch. AI can be wrong: check every line. Everything else works without AI.
- **Your data** and **Limitations**: read these once.
- **Export**: **Download applications (CSV)** and **Download status history (CSV)** give every
  field. They open in Excel or Google Sheets. Text that starts with `=`, `+`, `-` or `@` (for
  example a company named `-Acme Trading`) is written with an apostrophe in front (`'-Acme
  Trading`), so a spreadsheet shows it as text instead of running it as a formula. Importing
  the file again removes the apostrophe.
- **Import applications from CSV**: click **Download the CSV template** (the column names only),
  fill one row per application (company, role and status are required) and save it as
  comma-separated CSV (a semicolon-separated file is refused with a message saying so). Dates:
  `YYYY-MM-DD`, or `DD/MM/YYYY` (day first, so `05/12/2026` is 5 December). Choose the file
  (the **Import** button stays disabled until you do) and click **Import**. The report lists
  every rejected row with its row number and reason; duplicates (same company, role and applied
  date) are skipped and listed. Fix those rows and import them again.
- **Delete all my data**: type exactly `DELETE` (capital letters, no spaces) and click the
  button. Everything is removed and cannot be brought back. Anything else typed deletes nothing.

## Daily follow-up file (optional, local use)

From the repository folder, with the same Python as the app:

```
.venv\Scripts\python scripts\followups_daily.py      # Windows
.venv/bin/python scripts/followups_daily.py          # macOS / Linux
```

It writes today's list to `output/followups-YYYY-MM-DD.txt` in the repository (another folder:
`--output-dir DIR`; another database: `--db PATH`). `docs/deployment.md` shows how to run it
every morning with Windows Task Scheduler.
