# Limitations

What the tool cannot do, known issues, and ideas for later. Measured figures are in
`docs/methodology.md`.

## Matching skills

- **Dictionary only.** A skill not in `config/skills.yaml` is invisible. "AP" is not a synonym
  of Accounts payable, so "AP backlog" is not found (hold-out miss h18). Fix: add the synonym if
  the false positives are acceptable.
- **Not a hiring score.** The match lists dictionary words found in both texts. It says nothing
  about how good a candidate is or the chances of an interview. The rough text overlap only says
  whether the two texts use the same words; a resume can score high by repeating the posting.
- **Capitalised short names.** "Go to our careers page" at the start of a sentence is read as the
  Go language (hold-out miss h03). The same applies to "R" or "C" used as initials ("John C.
  Smith").
- **Short names before a hyphen.** "C-based", "R-based" or "AI-driven" are not found, because a
  `-` after a 1-2 character name blocks the match (added to stop "C-suite", "Go-live", "R&D").
- **Ordinary words.** Case-insensitive names can match ordinary use: "communication" in
  "corporate communication team", "presenting" in "presenting symptoms", "Snowflake" or "Agile"
  used as plain words. "Excel" and "Spark" are case-sensitive to reduce this, but "Excel at ..."
  at the start of a sentence still matches.
- **Negation outside the listed phrases is not detected** (the list is in
  `docs/methodology.md`). Examples that are treated as positive mentions: "without a C#
  background" (h07), "no prior AWS experience" (h16), "I lack SQL skills", "SQL is not
  required", "limited exposure to Python", "I have yet to learn Tableau", "Tableau: none", "no
  hands-on Azure".
- **Negation and line breaks.** Negation is checked within one line. If a PDF wraps "No
  experience in" and "Tableau" onto two lines, Tableau is counted as found.
- **Lists end at other words.** "Never used SPSS, SAS or R" negates all three, but "Never used
  SPSS and also R" negates only SPSS.
- **Overlaps.** The longest name wins, so "SQL Server" does not also count as SQL, and "SAP
  Ariba" does not also count as SAP. A job asking for SQL is not matched by a resume that only
  says "SQL Server".
- **One source line per skill.** Only the first line where a skill appears is kept as evidence.
- **Small labelled set.** 48 made-up passages written by the developer; hold-out precision
  (95.4%) is only just above the target. Real resumes may score lower.
- **English only.**

## Reading resumes

- PDF tables and columns may be read in the wrong order.
- A scanned PDF has no text and must be pasted (no OCR).
- Password-protected files must be unlocked first.
- DOCX headers, footers and text boxes are not read.
- The password-protected DOCX check is tested with the file header only, not a real
  Word-encrypted file.

## Dashboard

- The funnel's "ended" counts use the current status, so an application in No reply that later
  gets a reply moves out of that count.
- Days to reply needs an applied date and a real status move; an application entered straight at
  Interview has no reply date.
- Percentages appear only for groups of 10 or more applications, so with a small register most
  figures are counts only. This is on purpose.

## Redaction (for the optional AI part)

- Personal names, employer and school names are not removed. Anything outside the tested formats
  (for example a phone number with no leading `0` or `+`) is not removed either. The user must
  read and confirm the exact text before anything is sent.
- Over-redaction is possible (a purchase order number like `PO123456` is replaced as an ID).

## App and hosting

- AI wording suggestions are not built in this version; the Settings switch is shown as Off and
  disabled.
- One user, one computer: no accounts, no sharing, no sync between devices.
- The hosted demo keeps changes for the browser session only and sleeps after 12 hours without
  visitors; the first visit after that takes a while to wake it.
- The app reads settings (`DEMO_MODE`, `JOBS_DB_PATH`) from the environment; it does not load a
  `.env` file by itself. Set them in the shell before `streamlit run app.py` (see the README).
- Editing an application cannot change its status; status changes go through the status box so
  the history stays complete. A wrong status move is explained in the notes, not undone.
- The CSV import does not import status history (only the applications export has a matching
  import).
- The daily follow-up file is written only when the script runs; the Windows Task Scheduler job
  is optional and set up by the user.

## Next ideas

- Optional AI wording suggestions with redaction, a preview the user must confirm, and checks
  that every suggestion quotes a real resume line (planned as extras in the requirements).
- More negation phrases, measured on a larger labelled set first.
- A "copy evidence" button on the Match page.
