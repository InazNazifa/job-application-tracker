# Notes from issues #3 and #4 (documents and skills)

Temporary file. The main session folds each section into the doc named in its
heading, then deletes this file. Written 2026-12-05 on branch
`issue-3-4-documents-skills`.

## For docs/design.md (module interfaces the Match page will call in #5)

- `jobs.documents.read_resume_file(filename, data: bytes) -> str` reads an uploaded
  `.pdf` or `.docx`. `jobs.documents.read_pasted_text(text) -> str` checks pasted
  text. Both raise `DocumentError`, whose message is meant to be shown as it is.
  Saving a resume (unique version name) is not done here; the db layer wires it in.
- `jobs.skills.load_skills(path=config/skills.yaml) -> list[Skill]` raises
  `SkillsFileError` (message names the file). Load once and pass the list around.
- `jobs.skills.detect_skills(text, skills) -> SkillReport` with
  `found: {skill: source line}` and `negated: {skill: source line}`. Call it once on
  the resume and once on the job text. Required skills = job `found`; matched =
  required that are in resume `found`; missing = the rest; "mentioned but negated" =
  resume `negated`. Each dict value is the evidence line.

## For docs/methodology.md

### Reading resumes

Checks run on the raw bytes before any parser sees the file, in this order: not
empty; at most 5 MB (5,242,880 bytes); extension `.pdf` or `.docx` (any case);
first bytes match the extension (`%PDF-` for PDF, `PK\x03\x04` zip header for
DOCX). A `.docx` that starts with the OLE header (`D0 CF 11 E0 ...`) is reported as
password-protected or old `.doc`, because that is how Word saves an encrypted
`.docx`. PDF text comes from pdfplumber, page by page, joined with new lines. A PDF
that pdfminer reports as encrypted gives a password message; any other parser error
gives "This PDF is damaged and cannot be read." A PDF that opens but has no text gives
exactly "No text found, this may be a scanned image. Paste the text instead." DOCX
text comes from python-docx: every paragraph, then every table cell as its own
line (resumes often use tables). Pasted text is stripped and must be 50 to 100,000
characters. All extraction is offline.

### Finding skills

The dictionary is `config/skills.yaml`: 95 skills, 190 names and synonyms, in seven
groups (languages, data tools, databases, cloud, analytics methods, finance and
purchase-to-pay, pharma/regulated, soft skills). Rules, applied to each sentence
of each line:

1. **Whole word.** A name is found only when the character before and after is not
   a letter, digit or underscore. So R, Go and C are not found inside Rust,
   Google, Django or Crescent, and SQL is not found inside MySQL.
2. **C, C++ and C#.** A `+` or `#` straight after a name also blocks the match, so
   "C++" and "C#" are never read as C. They are their own skills.
3. **Short names.** Names and synonyms of 1-2 characters (R, Go, C, C#, AI, ML, JS)
   are case-sensitive, so "go ahead" is not Go. A `-` or `&` straight after a short
   name also blocks it, so "C-suite", "Go-live" and "R&D" are not skills. (This rule
   was added while tuning on the dev split; see below.)
4. **Case.** Everything else is case-insensitive, except skills marked
   `case_sensitive: true` in the YAML because they are also ordinary words: Excel
   ("I excel at") and Spark ("sparked interest").
5. **Synonyms** resolve to the canonical name ("PowerBI", "Power-BI" -> Power BI).
   Any run of spaces matches a space in a name.
6. **Overlaps.** Where two names overlap, the longest wins: "SQL Server" is found,
   not also SQL; "SAP Ariba" is Ariba, not also SAP.
7. **Source line.** Each skill keeps the first line it was found on, as evidence.
   A line longer than 300 characters is replaced by the sentence containing the skill.

### Negation (AC14)

The same rules apply to resume text and job text. A skill is negated when it comes
straight after one of these phrases in the same sentence (an optional "any" is
allowed after the phrase, as in "without any VBA"):

| Pattern | Example |
|---|---|
| no experience in X / no experience with X | "No experience in Tableau" |
| no X experience | "No SQL experience needed" |
| without X | "Built it without any VBA" |
| not familiar with X | "Not familiar with Azure or AWS" |
| never used X | "Never used SPSS" |
| no knowledge of X | "No knowledge of SAS is required" |

"no experience with X" is a small widening of the AC14 list ("in" only); it is the
common phrasing and is listed here so it is not hidden. If X is a list of skills
joined only by commas, slashes, brackets, "and", "or" or "nor", every skill in the
list is negated ("Never used SPSS, SAS or R"). Any other word between the phrase and
the skill breaks the link, so "No experience in Tableau, but I use Power BI" negates
Tableau only. In the resume a negated skill is not matched and is shown as
"mentioned but negated" with its line, unless the same skill is used positively on
another line, in which case it counts as found. In the job text a negated skill is
not counted as required.

### Measuring detection quality (AC18)

`evals/skills_labelled.yaml` holds 48 made-up passages (resume lines and job-text
lines): 26 dev and 22 hold-out, 92 distinct skills, 16 short-name cases, 11 negation
cases. Labels are by meaning (what a reader would say the passage claims or asks
for), not by what the dictionary happens to spell. Both splits were written before
the matcher existed. The dictionary and rules were tuned on dev only; hold-out was
run once after tuning and not changed after. Run `python scripts/evaluate_skills.py`.

Precision = skills found that are labelled / all skills found. Recall = labelled
skills found / all labelled skills. A negated skill that is reported as found counts
as a false positive. "Negation" counts passages where the reported negated set equals
the labelled one.

Targets (set before measuring): precision at least 95%, recall at least 90%.

| Split | Passages | TP | FP | FN | Precision | Recall | Negation cases | Target |
|---|---|---|---|---|---|---|---|---|
| dev | 26 | 61 | 0 | 0 | 100.0% | 100.0% | 6 of 6 | met |
| hold-out | 22 | 62 | 3 | 1 | 95.4% | 98.4% | 3 of 5 | met |

The dev figure is optimistic because it was tuned on; the hold-out figure is the
honest estimate. Hold-out precision is only just over the target (one more false
positive would miss it), and the set is small, so the figure is a rough guide.

Tuning on dev, first run: precision 95.3%, recall 100%, three false positives (d05
"R&D" as R, d20 "C-suite" as C, d27 "Go-live" as Go). Fixed by rule 3 (`-` or `&`
after a short name blocks the match). Second run: 100% / 100%.

Every hold-out miss (none were fixed, by design):

| Passage | Miss | Text | Why |
|---|---|---|---|
| h03 | false positive Go | "Go to our careers page and apply." | Capitalised "Go" at the start of a sentence is read as the language (known limit) |
| h07 | false positive C# | "Candidates without a C# background are welcome" | The word "a" between "without" and the skill breaks the negation link |
| h16 | false positive AWS | "No prior AWS experience is needed." | The word "prior" between "no" and the skill breaks the "no X experience" pattern |
| h18 | missed Accounts payable | "... cutting AP backlog by 30%" | "AP" is not a synonym of Accounts payable (left out on purpose: "AP" also means other things) |

Negation result on hold-out: 3 of 5 negation passages handled (h06, h08, h13); h07
and h16 failed for the reasons above. The requirements success measure "negation
cases handled (listed patterns) 6 of 6" is met on the exact listed patterns (dev 6
of 6 and the 11 unit-test cases); h07 and h16 use wordings outside the list.

## For docs/testing.md (real results, 2026-12-05, Python 3.12.14, Windows 10)

`pytest -q`: 93 passed (27 in `tests/test_documents.py`, 65 in `tests/test_skills.py`,
1 smoke test). `ruff check .`: all checks passed.

| AC | Test(s) | Result |
|---|---|---|
| AC10 (extraction) | `test_pdf_text_is_extracted`, `test_docx_text_is_extracted_including_tables`, `test_pasted_text_is_returned_stripped` | pass |
| AC11 | `test_empty_file_is_refused`, `test_file_over_5_mb_is_refused_before_parsing`, `test_file_of_exactly_5_mb_passes_the_size_check`, `test_other_extensions_are_refused` (5 cases), `test_renamed_executable_is_refused`, `test_pdf_renamed_as_docx_is_refused`, `test_corrupt_pdf_is_refused`, `test_truncated_pdf_is_refused`, `test_corrupt_docx_is_refused`, `test_zip_that_is_not_a_word_file_is_refused`, `test_password_protected_pdf_is_refused`, `test_password_protected_docx_is_refused`, `test_scanned_pdf_with_no_text_layer_gives_the_exact_message`, `test_docx_with_no_text_is_refused`, `test_upload_that_is_not_bytes_is_refused`, `test_empty_pasted_text_is_refused` (2), `test_pasted_text_under_50_characters_is_refused`, `test_very_long_pasted_text_is_refused`, `test_pasted_text_that_is_not_a_string_is_refused` | pass |
| AC12 | `test_shipped_dictionary_has_at_least_60_skills` (95), `test_shipped_dictionary_covers_the_required_groups`, `test_synonyms_resolve_to_the_canonical_name` (4), `test_finance_synonyms_resolve`, `test_adding_a_skill_needs_only_a_yaml_edit`, `test_bad_skills_file_gives_a_message_naming_the_file` (13 cases), `test_missing_skills_file_gives_a_message_naming_the_file` | pass |
| AC13 | `test_whole_word_and_case_rules` (22 pass/fail cases: R, Go, C, C++, C#, SQL, Excel, AI), `test_longest_overlapping_match_wins`, `test_each_skill_comes_with_its_source_line`, `test_a_very_long_line_gives_its_sentence_as_the_source` | pass |
| AC14 | `test_negated_skills_are_not_counted` (11 cases: 8 resume, 3 job text, all six patterns), `test_negation_stops_at_a_new_clause`, `test_negation_does_not_reach_the_next_sentence`, `test_skill_used_positively_elsewhere_counts_as_found` | pass |
| AC18 | `test_labelled_set_meets_the_size_rules`, `test_evaluation_script_reports_precision_and_recall_for_both_splits` (asserts the report, not the target) | pass; figures in methodology above |

Test fixtures are made-up files built inside the test files (a hand-written text
PDF, a PDF with no text layer, a PDF whose encryption entry fails the empty-password
check, python-docx documents, a fake `MZ` executable, an OLE header for a
password-protected DOCX, truncated and garbage files). No binary fixtures are
committed. The password-protected DOCX test uses only the OLE header, not a real
Word-encrypted file (no installed library can write one).

Timing (not a test, one run): `detect_skills` on a 150-line resume plus a 2,500-word
job text took 0.17 s on the dev machine.

## For docs/limitations.md

- **Dictionary only.** A skill not in `config/skills.yaml` is invisible. "AP" is not
  a synonym of Accounts payable, so "AP backlog" is not found (hold-out miss h18).
  Fix: add the synonym if the false positives are acceptable.
- **Capitalised short names.** "Go to our careers page" at the start of a sentence is
  read as the Go language (hold-out miss h03). The same applies to "R" or "C" used
  as initials ("John C. Smith").
- **Short names before a hyphen.** "C-based", "R-based" or "AI-driven" are not found,
  because a `-` after a 1-2 character name blocks the match (added to stop "C-suite",
  "Go-live", "R&D").
- **Ordinary words.** Case-insensitive names can match ordinary use: "communication"
  in "corporate communication team", "presenting" in "presenting symptoms",
  "Snowflake" or "Agile" used as plain words. "Excel" and "Spark" are case-sensitive
  to reduce this, but "Excel at ..." at the start of a sentence still matches.
- **Negation outside the listed phrases is not detected.** Examples that are treated
  as positive mentions: "without a C# background" (h07), "no prior AWS experience"
  (h16), "I lack SQL skills", "SQL is not required", "limited exposure to Python",
  "I have yet to learn Tableau", "Tableau: none", "no hands-on Azure".
- **Negation and line breaks.** Negation is checked within one line. If a PDF wraps
  "No experience in" and "Tableau" onto two lines, Tableau is counted as found.
- **Lists end at other words.** "Never used SPSS, SAS or R" negates all three, but
  "Never used SPSS and also R" negates only SPSS.
- **Overlaps.** The longest name wins, so "SQL Server" does not also count as SQL,
  and "SAP Ariba" does not also count as SAP. A job asking for SQL is not matched by
  a resume that only says "SQL Server".
- **One source line per skill.** Only the first line where a skill appears is kept as
  evidence.
- **PDF reading.** Tables and columns may be read in the wrong order. A scanned PDF
  has no text and must be pasted (no OCR). Password-protected files must be unlocked
  first. DOCX headers, footers and text boxes are not read.
- **Small labelled set.** 48 made-up passages written by the developer; hold-out
  precision (95.4%) is only just above the target. Real resumes may score lower.

## For docs/data-dictionary.md

**`config/skills.yaml`** (input, edited by hand). Top-level key `skills:`, a list of
entries:

| Field | Type | Required | Meaning |
|---|---|---|---|
| name | text | yes | Canonical skill name shown in the app; unique (case-insensitive) |
| synonyms | list of text | no | Other spellings that resolve to `name` |
| case_sensitive | true/false | no, default false | Match only the exact capitals; for names that are also ordinary words. Names of 1-2 characters are always case-sensitive |

**`evals/skills_labelled.yaml`** (made-up evaluation data). Keys `dev:` and
`holdout:`, each a list of passages:

| Field | Type | Meaning |
|---|---|---|
| id | text | d01... for dev, h01... for hold-out |
| text | text | Made-up resume or job-text passage (may span lines) |
| skills | list of skill names | Skills the passage claims or asks for, by meaning |
| negated | list of skill names | Skills mentioned only in negated form (optional) |
| tags | list | `short-name`, `negation` (optional; used for set counts) |

Source and licence: written for this project, all made up, same licence as the repo.

## For CHANGELOG.md (Unreleased, Added)

- Resume reading from PDF, DOCX or pasted text with size, type, magic-byte,
  password, damage and scanned-PDF checks (#3, AC10, AC11).
- Skill dictionary of 95 skills with synonyms in `config/skills.yaml`, whole-word
  matching with short-name and negation rules, source line per skill, and a labelled
  evaluation set with `scripts/evaluate_skills.py` (hold-out precision 95.4%, recall
  98.4%) (#4, AC12-AC14, AC18).
