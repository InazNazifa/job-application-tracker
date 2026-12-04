# Sample data

**Source:** made up by hand for this repository. **All data here is made up:** one made-up
person, made-up companies, made-up job texts and a made-up resume. No real person, company,
job posting or resume is used. Company names use the words Contoh and Sampel (Malay for
"example" and "sample"), Rekaan ("made up") and Example, so they read as invented; any match with
a real business is accidental. Links use `example.com` and the email uses `example.com`, which
are reserved for examples and never reach a real site or inbox. The phone number and the IC
number are invented (the IC uses place-of-birth code `00`, which is not a state code).
**Licence:** MIT, same as the repository.

| File | What it is for |
|---|---|
| `applications.csv` | 18 applications in the import format (`docs/data-dictionary.md`). Each starts as Applied (with applied and follow-up dates) or Saved. 10 are from LinkedIn and all 10 reached Applied, so a percentage can be shown for that source (a group needs 10 or more). |
| `status_moves.csv` | The later status changes, replayed through the normal status-change function: `application_number` (position in `applications.csv`, 1 = first data row), `to_status`, `changed_at`. |
| `resume_demo.txt` | A made-up resume as pasted text, with a made-up email, phone, address, IC number and link so redaction can be shown. |

After the moves the 18 applications end as: Saved 2, Applied 4, Screening 1, Interview 2,
Offer 1, Rejected 5, Withdrawn 1, No reply 2. Sources: LinkedIn 10, Company site 4, Referral 2,
Job board 1, Agency 1. The job texts mention dictionary skills (SQL, Python, Power BI, Excel, R,
purchase-to-pay, invoice matching and others), including one negated skill ("No SQL experience
needed") and a short-name trap ("Google Sheets").

## Dates move with today

The dates in these files are written as if today were **2026-12-05**. When the demo loads them
(`src/jobs/demo.py`), every date is moved forward by the number of days between 2026-12-05 and the
real today. So the demo always looks current: 4 follow-ups are overdue (by 3, 3, 5 and 7 days),
1 is due today and 2 are due in the coming days, whatever day the demo is opened.

The files themselves are never changed by the app; visitor edits stay in the session's in-memory
database.
