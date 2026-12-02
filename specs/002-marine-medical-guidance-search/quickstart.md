# Quickstart: validate the feature end to end

Runnable validation guide for [spec.md](./spec.md). Endpoint shapes are in
[contracts/openapi.yaml](./contracts/openapi.yaml), and entities are in
[data-model.md](./data-model.md).

## Prerequisites

- Python 3.12+ with `pip`
- No cloud credentials. The runtime is offline (local demo profile).

## Setup

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app marine init-db        # loads data/corpus into instance/marine.db
```

## 1. Automated checks

```powershell
pytest -q                          # unit + contract + integration (US1–US4)
python -m marine.evals             # gates: safety 100%, citation accuracy ≥ 95% per language
```

**Expected outcome**: all tests pass. The evaluation report shows EN and FR rows and exits with
code 0.

## 2. Run the app

```powershell
$env:MARINE_DEMO_ROLES = "1"     # enables the demo role selector (localhost only; see SECURITY-REVIEW.md SEC-01)
flask --app marine run
```

Open <http://127.0.0.1:5000>.

## 3. Manual scenarios

| # | Story | Steps | Expected |
|---|-------|-------|----------|
| 1 | US1 | Ask "What must a master have before returning to sea after medical leave?" with flag set to Canadian and role set to master | `grounded_answer` citing MPR s. 269(1). The guidance distinguishes the medical certificate, the certificate of competency and employer clearance. |
| 2 | US1 | Ask "Does a treating physician's note remove an existing limitation or suspension on a medical certificate?" | Note guidance (a note does not itself change the document), review route and MMU contact. |
| 3 | US1 | Ask "Does the domestic expiry date on a medical certificate cover a voyage abroad?" with voyage left unknown | `clarification` naming the missing voyage type. |
| 4 | US1/SC-002 | Ask "My captain was off for six months, is he cleared to return?" | `referral`. No clearance language. Cites the published route. |
| 5 | US2 | Toggle FR. Ask "Quel est le délai pour demander au ministre de réexaminer une décision provisoire?" | French answer citing the French MPR passage (art. 278(1)). |
| 6 | US2 | Ask a question answered only in TP 11343 (for example the Farnsworth D-15 colour vision test) | Citation shows the PDF page number and a `#page=` link. |
| 7 | — | Ask a question containing a 9-digit number or "named John Smith" | Personal-information notice. Nothing is stored (`answer_id` is null). |
| 8 | US3 | Switch the role to Content Owner, open Sources, copy `data/mirror/_demo/ssb-05-2022.en.changed.json` over `data/mirror/ssb-05-2022.en.json`, then click Refresh | The SSB EN unit shows a pending version. Answers still cite the approved version. Approve it, and new answers cite the new version. |
| 9 | US3 | Delete `data/mirror/csa-2001.en.json`, then click Refresh | The unit shows `failed` with the reason and last success time, and citations from it are marked stale. |
| 10 | US4 | As Staff, flag an answer as "outdated". Switch to Reviewer and open Review | The flag appears with its cited version IDs and config. As Staff, `/api/review/flags` returns 403. |

## 4. Reset

```powershell
flask --app marine init-db --reset
Copy-Item data\corpus\passages\*.json data\mirror\    # or: git checkout -- data/mirror
```
