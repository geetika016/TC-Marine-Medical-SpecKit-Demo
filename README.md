# Marine Medical Fitness Guidance Search (demo)

An internal, bilingual reference tool for Transport Canada Marine Safety and Security staff. It finds
published Canadian marine medical certification rules and examiner guidance and shows the exact
passages behind every answer.

> **Reference assistance only – never a decision.** The tool does not assess, clear or restrict any
> individual, and it holds no personal or medical information. It uses public sources and
> fabricated scenarios only.

Built spec-first with [Spec Kit](https://github.com/github/spec-kit). Start with the artifacts:

| Step | Artifact |
|------|----------|
| Constitution | [.specify/memory/constitution.md](.specify/memory/constitution.md) |
| Spec + clarifications | [specs/002-marine-medical-guidance-search/spec.md](specs/002-marine-medical-guidance-search/spec.md) |
| Plan, research, data model, contract | [plan.md](specs/002-marine-medical-guidance-search/plan.md), [research.md](specs/002-marine-medical-guidance-search/research.md), [data-model.md](specs/002-marine-medical-guidance-search/data-model.md), [contracts/openapi.yaml](specs/002-marine-medical-guidance-search/contracts/openapi.yaml) |
| Tasks | [tasks.md](specs/002-marine-medical-guidance-search/tasks.md) |
| Validation | [quickstart.md](specs/002-marine-medical-guidance-search/quickstart.md), [evaluation-report.md](specs/002-marine-medical-guidance-search/evaluation-report.md) |

## Run it

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
flask --app marine init-db
flask --app marine run            # http://127.0.0.1:5000
```

## Test and evaluate

```powershell
pytest                                     # unit + contract + integration (US1–US4)
python -m marine.evals --verbose           # gates: safety 100%, citation accuracy >= 95% per language
python -m marine.evals --report report.md  # Markdown report
```

CI (`.github/workflows/ci.yml`) runs both and fails the build if a gate fails.

## What is inside

- **Corpus** (`data/corpus/`): verbatim passages from 7 public sources in EN and FR, curated by
  `tools/curate_corpus.py` from the allow-listed URLs in `sources.json`:
  - Canada Shipping Act, 2001 and Marine Personnel Regulations (Justice Laws XML, by subsection);
  - the TC certificate page (by section);
  - TP 11343 and SSB 05/2022 (PDF, by page).
- **Agent** (`marine/agent.py`): a deterministic tool-calling orchestrator. It screens for
  personal information, detects the language, checks for individual determinations and scope,
  retrieves, screens untrusted content, composes the answer and finds the referral route. Every
  tool call appears in the visible trace.
- **Governance**: source versions follow pending → approved → retired, with hash-based refresh,
  visible failures, a not-in-force comparison mode, a discrepancy register, role-restricted review
  records and 90-day retention.

## Demo profile vs Azure profile

| Interface | Demo (this repo) | Azure (MAAT reference pattern) |
|-----------|------------------|--------------------------------|
| Retriever | In-process BM25 + EN/FR thesaurus | Foundry IQ knowledge base |
| Agent | Deterministic tool orchestration | Foundry Agent Service (same tools) |
| Composer | Extractive (verbatim) | GPT model constrained to cited passages |
| Record store / registry | SQLite | Cosmos DB |
| Roles | `X-Demo-Role` header | Entra ID app roles |

## Refresh the corpus (maintainers)

```powershell
pip install -r requirements-dev.txt
python tools/curate_corpus.py      # fetches only allow-listed URLs; rewrites data/corpus/passages and data/mirror
```
