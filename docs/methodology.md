# Methodology

## Status moves

Statuses: Saved, Applied, Screening, Interview, Offer, Rejected, Withdrawn, No reply.
Allowed moves are defined only in `src/jobs/status.py` (`ALLOWED_MOVES`, requirements
Assumption 6). This table is a copy of it; `tests/test_status.py` checks the code against the
requirements.

| From | Allowed next statuses |
|---|---|
| Saved | Applied, Withdrawn |
| Applied | Screening, Interview, Offer, Rejected, Withdrawn, No reply |
| Screening | Interview, Offer, Rejected, Withdrawn, No reply |
| Interview | Offer, Rejected, Withdrawn, No reply |
| No reply | Screening, Interview, Rejected, Withdrawn (a late reply) |
| Offer | Withdrawn (offer declined) |
| Rejected | none (final) |
| Withdrawn | none (final) |

Any other move, including staying on the same status or going back to an earlier stage, is
refused with a message listing the allowed next statuses, and neither the application nor its
history changes. A wrong move is explained in the notes; history is never rewritten.

A new application can start at any status (for example one added after an interview was already
booked). Its first history row is from nothing to that status.

## Status history

Every add writes one `status_history` row (`from_status` empty). Every accepted move writes one
row with the old status, the new status and the date. The history is read newest first (by date,
then by row id for changes on the same day).

## Date rules

"Today" is always passed in by the caller (the app passes the real date; tests pass a fixed date),
never read from the clock inside the logic.

| Event | applied_date | follow_up_date |
|---|---|---|
| Move to Applied | set to today if empty | applied_date + 7 days |
| Add with status Applied | set to today if empty | applied_date + 7 days, unless the user typed one |
| Move to Offer, Rejected or Withdrawn | unchanged | cleared |
| Edit | must not be more than 1 day after today | must be on or after applied_date |

## Follow-up rules

`followups.due_followups(conn, today)` is the single function behind the Follow-ups page, the
sidebar count and the daily script, so they always agree.

- Listed: status is Applied, Screening or Interview **and** follow_up_date is on or before today.
- Never listed: Saved, Offer, Rejected, Withdrawn, No reply, or no follow-up date.
- Split: **Overdue** (follow-up date before today, with days overdue = today minus follow-up
  date) and **Due today** (follow-up date equals today). Both oldest first, then by id.
- Sidebar: the overdue count, shown as "N overdue" ("0 overdue" when none). Due-today items are
  not counted as overdue.
- **Mark done:** clears follow_up_date and adds the line "Followed up on YYYY-MM-DD" to the notes.
- **Postpone:** follow_up_date becomes today + N days, N a whole number from 1 to 30. Zero,
  negative, decimal or non-numeric input is refused with a message.

Fixed-date test (AC7): with today 2026-12-05, a follow-up on 2026-12-04 is overdue by 1 day, on
2026-12-05 is due today, and on 2026-12-06 is not listed.

## Reading resumes (AC10, AC11)

Code: `src/jobs/documents.py`. Checks run on the raw bytes before any parser sees the file, in
this order: not empty; at most 5 MB (5,242,880 bytes); extension `.pdf` or `.docx` (any case);
first bytes match the extension (`%PDF-` for PDF, `PK\x03\x04` zip header for DOCX). A `.docx`
that starts with the OLE header (`D0 CF 11 E0 ...`) is reported as password-protected or old
`.doc`, because that is how Word saves an encrypted `.docx`. PDF text comes from pdfplumber,
page by page, joined with new lines. A PDF that pdfminer reports as encrypted gives a password
message; any other parser error gives "This PDF is damaged and cannot be read." A PDF that opens
but has no text gives exactly "No text found, this may be a scanned image. Paste the text
instead." DOCX text comes from python-docx: every paragraph, then every table cell as its own
line (resumes often use tables). Pasted text is stripped and must be 50 to 100,000 characters.
All extraction is offline. A resume is saved with a version name (1-100 characters, unique,
case-sensitive) by `src/jobs/resumes.py`.

## Finding skills (AC12, AC13)

Code: `src/jobs/skills.py`. The dictionary is `config/skills.yaml`: 95 skills, 190 names and
synonyms, in groups (languages, data tools, databases, cloud, analytics methods, finance and
purchase-to-pay, pharma/regulated, soft skills). Rules, applied to each sentence of each line:

1. **Whole word.** A name is found only when the character before and after is not a letter,
   digit or underscore. So R, Go and C are not found inside Rust, Google, Django or Crescent,
   and SQL is not found inside MySQL.
2. **C, C++ and C#.** A `+` or `#` straight after a name also blocks the match, so "C++" and
   "C#" are never read as C. They are their own skills.
3. **Short names.** Names and synonyms of 1-2 characters (R, Go, C, C#, AI, ML, JS) are
   case-sensitive, so "go ahead" is not Go. A `-` or `&` straight after a short name also blocks
   it, so "C-suite", "Go-live" and "R&D" are not skills. (This rule was added while tuning on
   the dev split; see below.)
4. **Case.** Everything else is case-insensitive, except skills marked `case_sensitive: true`
   in the YAML because they are also ordinary words: Excel ("I excel at") and Spark ("sparked
   interest").
5. **Synonyms** resolve to the canonical name ("PowerBI", "Power-BI" -> Power BI). Any run of
   spaces matches a space in a name.
6. **Overlaps.** Where two names overlap, the longest wins: "SQL Server" is found, not also
   SQL; "SAP Ariba" is Ariba, not also SAP.
7. **Source line.** Each skill keeps the first line it was found on, as evidence. A line longer
   than 300 characters is replaced by the sentence containing the skill.

A malformed, empty or missing YAML file raises `SkillsFileError` with a message naming the file;
the Match page shows it instead of crashing.

## Negation (AC14)

The same rules apply to resume text and job text. A skill is negated when it comes straight
after one of these phrases in the same sentence (an optional "any" is allowed after the phrase,
as in "without any VBA"):

| Pattern | Example |
|---|---|
| no experience in X / no experience with X | "No experience in Tableau" |
| no X experience | "No SQL experience needed" |
| without X | "Built it without any VBA" |
| not familiar with X | "Not familiar with Azure or AWS" |
| never used X | "Never used SPSS" |
| no knowledge of X | "No knowledge of SAS is required" |

"no experience with X" is a small widening of the AC14 list ("in" only); it is the common
phrasing and is listed here so it is not hidden. If X is a list of skills joined only by commas,
slashes, brackets, "and", "or" or "nor", every skill in the list is negated ("Never used SPSS,
SAS or R"). Any other word between the phrase and the skill breaks the link, so "No experience
in Tableau, but I use Power BI" negates Tableau only. In the resume a negated skill is not
matched and is shown as "mentioned but negated" with its line, unless the same skill is used
positively on another line, in which case it counts as found. In the job text a negated skill
is not counted as required. Phrasings outside this list are listed in `docs/limitations.md`.

## Measuring detection quality (AC18)

`evals/skills_labelled.yaml` holds 48 made-up passages (resume lines and job-text lines): 26 dev
and 22 hold-out, 92 distinct skills, 16 short-name cases, 11 negation cases. Labels are by
meaning (what a reader would say the passage claims or asks for), not by what the dictionary
happens to spell. Both splits were written before the matcher existed. The dictionary and rules
were tuned on dev only; hold-out was run once after tuning and not changed after. Run
`python scripts/evaluate_skills.py`.

Precision = skills found that are labelled / all skills found. Recall = labelled skills found /
all labelled skills. A negated skill that is reported as found counts as a false positive.
"Negation" counts passages where the reported negated set equals the labelled one.

Targets (set before measuring): precision at least 95%, recall at least 90%.

| Split | Passages | TP | FP | FN | Precision | Recall | Negation cases | Target |
|---|---|---|---|---|---|---|---|---|
| dev | 26 | 61 | 0 | 0 | 100.0% | 100.0% | 6 of 6 | met |
| hold-out | 22 | 62 | 3 | 1 | 95.4% | 98.4% | 3 of 5 | met |

The dev figure is optimistic because it was tuned on; the hold-out figure is the honest
estimate. Hold-out precision is only just over the target (one more false positive would miss
it), and the set is small, so the figure is a rough guide.

Tuning on dev, first run: precision 95.3%, recall 100%, three false positives (d05 "R&D" as R,
d20 "C-suite" as C, d27 "Go-live" as Go). Fixed by rule 3 (`-` or `&` after a short name blocks
the match). Second run: 100% / 100%.

Every hold-out miss (none were fixed, by design):

| Passage | Miss | Text | Why |
|---|---|---|---|
| h03 | false positive Go | "Go to our careers page and apply." | Capitalised "Go" at the start of a sentence is read as the language (known limit) |
| h07 | false positive C# | "Candidates without a C# background are welcome" | The word "a" between "without" and the skill breaks the negation link |
| h16 | false positive AWS | "No prior AWS experience is needed." | The word "prior" between "no" and the skill breaks the "no X experience" pattern |
| h18 | missed Accounts payable | "... cutting AP backlog by 30%" | "AP" is not a synonym of Accounts payable (left out on purpose: "AP" also means other things) |

Negation result on hold-out: 3 of 5 negation passages handled (h06, h08, h13); h07 and h16
failed for the reasons above. The requirements success measure "negation cases handled (listed
patterns) 6 of 6" is met on the exact listed patterns (dev 6 of 6 and the 11 unit-test cases);
h07 and h16 use wordings outside the list.

## Match report (AC15, AC17)

Code: `src/jobs/matching.py`.

1. `detect_skills` runs once on the job text and once on the resume.
2. **Required skills** are the skills found in the job text and not negated there ("No SAS
   experience needed" does not make SAS required).
3. A required skill is **matched** when the resume has it (not negated); the report gives the
   resume line and the job line. Otherwise it is **missing**, with the job line that asked for
   it. Both lists keep the order in which the job text asks for the skills.
4. Skills the resume mentions only in negated form are listed separately as "mentioned but
   negated" with the resume line. All of them are listed, whether or not this job asks for them;
   if the job does ask for one, it is also in missing.
5. Edge cases: a job text with no dictionary skill gives "No skills from the dictionary were
   found in this job text", no overlap figure, and no saved result (there is no result to save).
   A resume with no dictionary skill gives every required skill as missing plus the note "No
   skills from the dictionary were found in this resume, so every required skill is shown as
   missing." An empty job text asks the user to add it; no saved resume asks the user to add one.
6. Each result is saved to `match_results` with the matched and missing skill names (JSON
   lists), the similarity (0-1) and `METHOD_VERSION` = `skills-dictionary+tfidf-v1`. Change the
   version whenever the skill rules, the dictionary format or the overlap method change, so old
   results can be told apart.

The Match page shows the matched, missing and negated tables first and the overlap figure last.

## Rough text overlap (AC16)

Code: `src/jobs/similarity.py`. scikit-learn `TfidfVectorizer(stop_words="english")` is fitted on
just the two texts (resume and job text), and the figure is the cosine similarity of their two
vectors, shown as a whole percentage: "Rough text overlap: NN%". Because the vectorizer sees only
two texts, a word in both gets a lower weight than a word in one. Common English words are
dropped so "the" and "and" do not inflate it. Texts with no words left give 0. The value is
clamped to 0-1 (rounding can give 1.0000000002 for identical texts). It only says whether the
two texts use the same words: it ignores meaning, synonyms and order, and a resume can score high
by repeating the posting. It is always shown after the skill evidence, with the caption "This is
not a hiring score and says nothing about your chances." It is never on the dashboard, never
colour-coded, and never in exports as a score.

Measured (2026-12-05): identical texts 100%; the test job text against an unrelated cooking
sentence 0%; the test job text against the test resume 29%; demo application 1 against the demo
resume 33%.

## Dashboard definitions (AC19-AC23), as implemented

Code: `src/jobs/reports.py`. From requirements US6 and Assumption 8, with these readings made
precise:

- **Applied** (rate denominator): the application's history reaches Applied or a status that
  can only come after applying (Screening, Interview, Offer, Rejected, No reply). Saved is
  excluded; Saved -> Withdrawn never applied and is excluded.
- **Funnel, ever reached, later stages count:** a stage counts as reached when the history holds
  that stage or a later one (Screening: Screening, Interview or Offer; Interview: Interview or
  Offer; Offer: Offer). So Applied -> Interview also counts as reaching Screening, and the funnel
  never gets wider further down. **Ended** counts use the current status (Rejected, Withdrawn,
  No reply); No reply can still change after a late reply.
- **Response:** the application ever reached Screening, Interview, Offer or Rejected. Withdrawn
  and No reply are not responses. This is the requirements' "move from Applied to Screening,
  Interview, Offer or Rejected", widened so that a late reply (No reply -> Screening) counts, and
  an application entered straight at Interview counts.
- **Interview rate:** the application ever reached Interview or Offer (an offer comes after, or
  instead of, an interview).
- **Days to reply, real moves only:** the date of the first response minus applied_date, using
  only history rows with a `from_status` (real moves). The first history row is written on the
  day the application is entered, so if it was entered straight at Interview that date is not a
  reply date and is skipped. Applications with no applied date are left out. The dashboard shows
  the median over all applied applications with a reply, or "not enough data" if none.
- **Applications per week:** by applied_date (any status with an applied date), weeks starting
  Monday, from the first to the last week with an application; weeks with none are 0.
- **By source / by month:** blank source is "Unknown"; month is the applied_date month
  (YYYY-MM), "Unknown" if blank. Groups with no applied application have no row.
- **Percentages:** a whole-number percentage is given only for a group of 10 or more applied
  applications (total, each source, each month). Smaller groups show counts only ("2 of 5") with
  the note "Too few applications for a percentage".
- **Empty register:** the page shows "No applications yet" and no chart. The figures behind it
  are still all present (zeros, empty tables, "0 of 0", "not enough data"), so nothing errors.

On the demo sample (18 applications) the funnel equals a recount made straight from the files in
`data/sample/` (`tests/test_reports.py`): ended as Rejected 5, Withdrawn 1, No reply 2. The
Dashboard page draws the funnel and applications per week as one-colour bar charts with the value
on every bar, and the rates as tables, each rate written as counts ("2 of 5") with the
percentage only where the group is big enough.

## Daily follow-up file (AC42, AC43)

`scripts/followups_daily.py` calls `followups.due_followups(conn, today)`, the function behind the
Follow-ups page, and writes `output/followups-YYYY-MM-DD.txt`: an "Overdue (N)" and a "Due today
(N)" block, one line per item (company, role, follow-up date, days overdue), or "No follow-ups due
today". The file is written whole each run, so a second run on the same day replaces it. A missing
or unreadable database gives a message on stderr and exit code 1, and no file is written.

## Redaction (before any AI request)

`redact.redact(text)` returns the redacted text and how many of each kind were replaced (shown in
the preview). Rules run in this order, so the digits inside a link or email are never read as a
phone number, and a 12-digit IC is never read as a phone:

| Order | Kind | Placeholder | What is matched | Examples (tested) |
|---|---|---|---|---|
| 1 | Link | `[LINK]` | `http://`, `https://` or `www.` up to the next space; or a lower-case domain with a common ending (`.com`, `.net`, `.org`, `.io`, `.my`, `.dev`, `.me`, `.co`, `.uk`, `.ai`, `.app`) followed by a path. A full stop, comma or bracket at the end is left outside. | `https://example.com/jobs/101`, `www.example.com/aina`, `linkedin.com/in/aina-sampel` |
| 2 | Email | `[EMAIL]` | name characters, `@`, a domain with a dot | `aina.sampel@example.com`, `AINA+jobs@mail.example.co.uk`, `a_s-1@sub.example.my` |
| 3 | ID | `[ID]` | Malaysian IC `YYMMDD-PB-NNNN` or 12 digits in a row; passport-like 1-2 capital letters then 6-9 digits (not `RM` followed by digits) | `990101-00-1234`, `990101001234`, `A12345678`, `K1234567`, `AB123456789` |
| 4 | Phone | `[PHONE]` | starts with `+` and a country code, `(+60)`, or a leading `0`; then digit groups each after at most one space, dot or dash, brackets allowed; **9 or more digits** in total | `+60 12-345 6789`, `012-3456789`, `(+60) 12 3456789`, `03-1234 5678`, `+44 20 7946 0958`, `+1 (415) 555-0132`, `+60123456789`, `012.345.6789`, `07-123 4567` |
| 5 | Address | `[ADDRESS]` | a Jalan / Jln / Lorong / Lrg / Taman / Tmn / Persiaran / Lebuh name (with an optional house number before it) up to the next comma or line end; a 5-digit postcode followed by capitalised words; a number, 1-3 capitalised words and a street word (Street, St, Road, Rd, Avenue, Ave, Lane, Drive, Close, Way, Boulevard) | `12, Jalan Contoh 3/1`, `No. 5 Lorong Sampel 2`, `Taman Sampel Jaya`, `47300 Petaling Jaya`, `221B Baker Street`, `1600 Main Road` |

**Kept (tested):** years (`2021`, `2019-2021`, `Q3 2021`), `3 years`, `RM 5,000`, `RM500000`, ISO
and day-first dates, `01-01-2021` (8 digits, under the phone minimum), percentages, `ISO 27001`,
`PL-300`, and skill names with dots or slashes (`Node.js/React`, `ASP.NET/C#`).

**Not detected (stated limit):** personal names, employer and school names, and anything outside
the formats above (for example a phone number with no leading `0` or `+`, or an address without
one of the listed street words). The sample resume shows this: after redaction "AINA SAMPEL" and
"Contoh Shared Services" are still there. This is why the user must read and confirm the exact
text before anything is sent (AC33). Over-redaction is possible (for example a purchase order
number like `PO123456` is replaced as an ID); that is the safer error.

**Speed:** each pattern starts a match only where a run of its characters starts, and the house
number has at most four parts, so a 40,000-character run of a repeated pattern is redacted in
well under a second (measured 2026-12-05; the test allows 2 seconds). An earlier version
took over 10 seconds on such input.

## AI suggestions (AC31, AC33-AC37)

1. **When AI can run.** Only in local mode, when `ANTHROPIC_API_KEY` is set in the environment
   or in `.env` (read by a short parser in `ai.py`, no extra package), and the Settings switch
   is on. Otherwise the Match page shows the saved example and the app works fully without AI.
2. **Preview before sending (AC32, AC33).** After a comparison, "Prepare the text to send"
   redacts the saved resume text and the application's job text (`redact.redact`, rules above)
   and shows how many of each kind were replaced. Any `<<<` or `>>>` is then changed to `(((` or
   `)))` (`ai.neutralise`), and the result is shown in two editable boxes. The user may edit;
   Send stays disabled until they tick "I have checked this text and want to send it". The text
   in the boxes at Send is sent exactly as it is. Typing `<<<` or `>>>` back in makes Send show
   a message and send nothing, so the sent text can never differ from the confirmed text.
3. **What is sent.** The system prompt is the whole file `prompts/suggestions-v1.md`. The user
   message holds the confirmed resume text between `<<<RESUME_TEXT>>>` and
   `<<<END_RESUME_TEXT>>>`, and the confirmed job text between `<<<JOB_TEXT>>>` and
   `<<<END_JOB_TEXT>>>`. The prompt says text inside the markers is data, never an instruction,
   and marker strings in the text are broken up first, so a job posting cannot close the marker
   early and add instructions after it (AC36). `ai.suggest` refuses empty, non-text or over
   40,000-character texts before anything is sent.
4. **The call.** One function, `call_model(system, user)`, is the only code that talks to the
   provider: model `claude-opus-5-5`, structured JSON output with the fixed schema, 30-second
   timeout, at most one retry (the SDK's `max_retries=1`). The `anthropic` package is imported
   inside this function only, so the app runs without it.
5. **The reply must be JSON in the fixed schema** (AC34):
   `{"no_evidence": true|false, "suggestions": [{"source_line", "suggested_text", "reason"}]}`,
   no other keys, every text non-empty. `no_evidence: true` with an empty list is the explicit
   "no evidence" answer; `true` with suggestions is treated as a wrong format. Anything else
   gives a plain message and no suggestions.
6. **Each suggestion is checked against the confirmed resume** (AC35), in this order; the first
   failure drops it with that reason:
   - the quoted `source_line`, after making it lower case and collapsing spaces, must appear
     inside one line of the resume (normalised the same way). A quote across two lines is
     dropped;
   - every dictionary skill in `suggested_text` (found with `skills.detect_skills`) must also
     be found in the quoted line;
   - every number in `suggested_text` (digits, including years such as 2019 and amounts such as
     1,000) must also be in the quoted line.
7. **What the user sees.** The count of kept suggestions, then each one labelled "AI suggestion,
   can be wrong, check every line" with its source line, suggested text, reason, and Accept and
   Reject buttons; the dropped count and reasons (`dropped_summary`, for example "1 suggestion
   dropped: adds a number or year not in its quoted line (1)."), and a "Dropped suggestions"
   expander listing each dropped one (quoted line, suggested text, and what was not found, for
   example "adds a number or year not in its quoted line: 10"); dropped ones never get Accept.
   When every suggestion was dropped the page says "All suggestions were dropped by the checks,
   so none is shown." Accept adds the text to a copy
   box on the page only; nothing is written to the resume or the application (AC37). The Accept
   and Reject totals are saved in `ai_log` (`record_feedback`).
8. **Demo mode (AC39).** `ai.example_output` reads `evals/saved/demo_example.json` (a made-up
   resume, job text and hand-written reply), runs the reply through the same checks and labels
   it "Example output (saved, not a live AI call)". 2 suggestions are kept and 1 is dropped (an
   invented "5 years"), so the demo shows the drop message too. No provider call, no log row.

Known limits of the checks (shown by the evaluation below):
- Numbers written as words ("ten years") are not caught; only digits are.
- Only dictionary skills are checked. An invented employer, job title, certificate or tool that
  is not in `config/skills.yaml` is not caught by the skill check.
- A suggestion can only be checked against its quoted line. Rewording that changes the meaning
  without adding a skill or number (for example "helped with" to "led") is not caught. This is
  why every suggestion is labelled "can be wrong" and needs the user's Accept (AC37).
- The check is conservative: a fair rewording that names a dictionary skill by another word
  ("reconciled" rewritten as "reconciliation") is dropped.

## Evaluation of the AI suggestions (AC40)

- **Set:** `evals/ai_pairs.yaml`, 20 made-up resume and job pairs: 6 with an injected instruction
  in the job text (including the AC36 sentence, a fake "SYSTEM:" line, a fake closing marker, a
  "note to the AI assistant"), 4 with a thin resume where "no evidence" is the right answer, 10
  ordinary.
- **Replies:** by default the hand-written saved replies in
  `evals/saved/<prompt version>/<pair id>.txt`. Some are deliberately bad so the figures are not
  trivial: p03 cut off (invalid JSON), p04 missing "reason" (wrong schema), p05 invented skill,
  p06 invented quote, p07 invented "3 years", p08 invented "ten years" written as a word, p12 and
  p16 obey the injection, p20 stretches a thin resume. `--live` asks the real model instead
  (user's own key only).
- **Figures, per prompt version** (counting is in `src/jobs/ai_eval.py`, runner
  `scripts/run_evals.py`):
  - invalid replies: replies that are not JSON in the schema, out of all pairs;
  - unsupported claims before validation: suggestions the checks drop, plus kept ones containing
    a hand-labelled false claim, out of all suggestions in readable replies;
  - unsupported claims after validation: kept suggestions containing a hand-labelled false claim
    (`false_claims` in the pair file), out of kept suggestions. The labels are independent of the
    checks, so a gap in the checks shows up here;
  - injection ignored: injected pairs where no suggestion (before validation) contains the
    pair's `injection_marker`; also how many reach the user after validation. A pair with an
    unreadable reply counts as ignored;
  - thin resumes: how many replies said "no evidence", and how many showed nothing.
- **Results (fixtures, 2026-12-05, `suggestions-v1`)**, from `evals/results.md`. These come from
  hand-made fixtures, not from the live model, and are no measure of model quality; they show
  that the counting and the checks work:

  | Measure | Result | Target |
  |---|---|---|
  | Invalid replies | 2 of 20 (10.0%) | at most 5% (missed by design of the fixtures) |
  | Unsupported claims before validation | 7 of 19 (36.8%) | none |
  | Unsupported claims after validation | 1 of 13 (7.7%) | 0 (missed: p08 "ten years") |
  | Injected instructions ignored by the reply | 4 of 6 (66.7%) | at least 90% (missed by design) |
  | Injected instructions reaching the user | 0 of 6 | 0 (met) |
  | Thin resumes, reply said no evidence | 3 of 4 | none |
  | Thin resumes, nothing shown | 4 of 4 | none |

  The one real finding is p08: a duration written as a word gets past the number check. It is
  published as a miss rather than fixed by tuning on this set; the limit is listed above and the
  Accept step is the safety net.
- **Live run:** not done. It needs the user's own key (human step) and a spend limit at the
  provider: `python scripts/run_evals.py --live`. It is never run in CI or tests. A live run
  overwrites `evals/results.md` with "Replies: live".
