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

## AI suggestions (optional)

- AI can be wrong. The checks catch invented quotes, dictionary skills and numbers written in
  digits, but not numbers written as words ("ten years", the published p08 miss), skills or
  employers not in the dictionary, or a change of meaning ("helped with" to "led"). The user
  must check every line and Accept only what is true.
- A fair rewording that names a skill by another word ("reconciled" as "reconciliation") is
  dropped: the checks prefer dropping a good suggestion to showing a wrong one.
- Live AI runs only in local mode with the user's own key; the hosted demo shows a saved example
  only. The evaluation figures come from hand-made fixtures; no live run has been measured.
- If the user types `<<<` or `>>>` into the preview, Send is refused until they are removed.
- Accepted suggestions go to a copy box on the page and are not saved; they are gone after a new
  comparison or a page reload.

## App and hosting

- One user, one computer: no accounts, no sharing, no sync between devices.
- The hosted demo keeps changes for the browser session only and sleeps after 12 hours without
  visitors; the first visit after that takes a while to wake it.
- The app reads settings (`DEMO_MODE`, `JOBS_DB_PATH`) from the environment; it does not load
  them from a `.env` file (only `ANTHROPIC_API_KEY` is also read from `.env`). Set them in the
  shell before `streamlit run app.py` (see the README).
- Editing an application cannot change its status; status changes go through the status box so
  the history stays complete. A wrong status move is explained in the notes, not undone.
- The CSV import does not import status history (only the applications export has a matching
  import).
- The daily follow-up file is written only when the script runs; the Windows Task Scheduler job
  is optional and set up by the user.
- Postpone: the number box allows only 1-30 in the browser, so 0, 31 or text cannot be entered
  there; the app also refuses out-of-range values in its own logic (AC8 tests).
- Wrong file type on upload: Streamlit's file picker refuses it with its own message ("Invalid
  file extension ... Allowed: ...") before the app's check runs. The app's own check (for
  example "'a.txt' is not a .csv file.") still guards the logic and is tested.
- The rough text overlap line still shows when the resume has no dictionary skill: it compares
  words, not skills, and AC16 places it after the evidence. Read the evidence, not the
  percentage.

## Next ideas

- Catch durations written as words ("ten years") in the AI number check, then rerun the
  evaluation.
- More negation phrases, measured on a larger labelled set first.
- A "copy evidence" button on the Match page.
