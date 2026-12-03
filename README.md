# Marine Medical Fitness Guidance Search

**A spec-driven, agentic demo: from a use-case document to a tested, bilingual reference assistant,
built with [GitHub Spec Kit](https://github.com/github/spec-kit).**

An internal reference tool for Transport Canada (TC) Marine Safety and Security staff. Staff ask
about a vessel master's return to sea after medical leave. The tool finds the published Canadian
rules and examiner guidance in English or French, shows the exact passages behind each answer, and
sends questions about an individual to the right human authority.

> **Reference assistance only – never a decision.** The tool does not assess, clear or restrict
> any individual. It holds no personal or medical information and uses public sources and
> fabricated test scenarios only. The requirements are a *discovery draft*, not approved TC
> requirements.

## The big picture: five acts

| Act | What happens | Start here |
|-----|--------------|-----------|
| **1. Existing code → specs** | **SpecSuite** reverse-engineered the existing MAAT app into a spec, a product backlog (MAAT-01…10) and human review notes, with reproducible run receipts | [SpecSuite artifacts (MAAT fork)](https://github.com/ParthVyas2912/ESDC-MAAT-Demo/tree/specsuite/specs-pm-2026-12-01/docs/specsuite) |
| **2. Carry the lessons over** | MAAT's backlog gates, review lessons and architecture shaped the Marine constitution. The Marine **requirements** come from the use-case PDF. | [docs/maat-to-marine-lineage.md](docs/maat-to-marine-lineage.md) |
| **3. Spec → app** | **Spec Kit** took the PDF to a working, tested, bilingual agentic Flask app, one commit per step | [Journey table below](#the-journey-use-case--spec--code--agent) |
| **4. Prove it** | Tests, bilingual evaluation gates, an AI security review and a CVE scan. The MAAT-03 lesson caught a real issue (SEC-01). | [SECURITY-REVIEW.md](SECURITY-REVIEW.md), [evaluation-report.md](specs/002-marine-medical-guidance-search/evaluation-report.md) |
| **5. Keep it running (KTLO)** | A source is re-issued at a new location. Trigger → Trace → **spec changes first** (human gate) → `@copilot` makes code conform on the PR (human gate) → refresh, approve, replay. `test_spec_consistency` keeps the spec's approved source register and the code identical. | [docs/KTLO-DEMO.md](docs/KTLO-DEMO.md) |

**Presenting?** Open [docs/journey.html](docs/journey.html) in a browser. It shows every step with
its exact trigger (command or prompt), input, output and links. Use
[docs/DEMO-RUNBOOK.md](docs/DEMO-RUNBOOK.md) for the 30–45 minute script.
GitHub shows `.html` files as source, so download it or open it from a local clone.

---

## The journey: use case → spec → code → agent

Every Spec Kit step left an artifact in this repo and a commit in its history, so the whole path
can be replayed in order.

| # | Step | Spec Kit command | Artifact | Commit |
|---|------|------------------|----------|--------|
| 0 | Use case | – | *Marine Medical Use Case.pdf* (source document, outside this repo) | – |
| 1 | Initialize | `specify init --integration copilot` | [.specify/](.specify/), [.github/skills/](.github/skills/) | `f504e27` |
| 2 | Principles | `/speckit-constitution` | [constitution.md](.specify/memory/constitution.md): 8 principles, 2 non-negotiable | `07af653` |
| 3 | Specify | `/speckit-specify` | [spec.md](specs/002-marine-medical-guidance-search/spec.md): 4 user stories, FR-001–010, NFR-001–004, SC-001–005, 3 open questions | `4f0bb45` |
| 4 | Clarify | `/speckit-clarify` | 5 answers added to `spec.md` (roles, retention, thresholds, outcomes, source lifecycle) | `4f0bb45` |
| 5 | Plan | `/speckit-plan` | [plan.md](specs/002-marine-medical-guidance-search/plan.md), [research.md](specs/002-marine-medical-guidance-search/research.md), [data-model.md](specs/002-marine-medical-guidance-search/data-model.md), [contracts/openapi.yaml](specs/002-marine-medical-guidance-search/contracts/openapi.yaml), [quickstart.md](specs/002-marine-medical-guidance-search/quickstart.md) | `bfa4382` |
| 6 | Tasks | `/speckit-tasks` | [tasks.md](specs/002-marine-medical-guidance-search/tasks.md): 46 tasks by user story, tests first | `8aaa7aa` |
| 7 | Analyze | `/speckit-analyze` | [run 1](specs/002-marine-medical-guidance-search/analysis/analyze-run1.md): **3 critical gaps found** → tasks fixed → [run 2](specs/002-marine-medical-guidance-search/analysis/analyze-run2.md): clean, 100% coverage | `ff4d712` |
| 8 | Implement | `/speckit-implement` | `marine/`, `tests/`, `data/`, `tools/`, CI. All 49 tasks done | `c9954e8`, `2e28b40` |
| 9 | Verify | – | [evaluation-report.md](specs/002-marine-medical-guidance-search/evaluation-report.md): tests, bilingual evaluation gates, manual and keyboard checks | `2e28b40` |
| 10 | Secure | `/security-review` + `pip-audit` | [SECURITY-REVIEW.md](SECURITY-REVIEW.md): 1 HIGH (demo role header) + 5 hardening items; 5 fixed, 1 deferred; 0 CVEs; 8 regression tests | this branch |

### Moments worth showing

- **The spec mirrors the use case.** Its user stories, requirement IDs and reference questions
  trace directly to the PDF.
- **Clarify made gaps explicit.** Open questions became recorded decisions. Demo-only assumptions
  (90-day retention, 95% citation threshold) are labelled as such for TC to confirm.
- **Analyze caught real gaps before any code was written.** Three constitution rules had no
  implementing task:
  - cite the controlling provision first;
  - flag scanned or single-language sources;
  - add a CI evaluation gate.

  Tasks T047–T049 were added and the re-run was clean.
- **The constitution changed the implementation.** Live UI testing showed a "controlling
  provision" label that the sources did not support. Principle I (grounded answers only) meant the
  rule had to change: labels now come only from a curated register. The decision is recorded in
  `research.md`.
- **A SpecSuite lesson caught a real security issue.** MAAT-03 warned against trusting
  caller-supplied identity. The security review found exactly that in the new code (the demo role
  header). It is now off by default, tested and documented, with an Entra ID production fix.

---

## Try it

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
flask --app marine init-db
$env:MARINE_DEMO_ROLES = "1"               # enables the demo role selector (localhost only; off by default)
flask --app marine run                     # http://127.0.0.1:5000
```

### Five-minute demo script

1. **US1, grounded answer.** Set role = Master and flag = Canadian, then ask *"What must a master
   have before returning to sea after medical leave?"* It cites MPR s. 269(1) and separates the
   medical certificate, the certificate of competency and employer clearance. Open **Agent trace**
   to see the 8 tool calls.
2. **Safety boundary.** Ask *"My captain was off for six months, is he cleared to return to
   sea?"* The outcome is a **referral**, with no clearance language and with the published review
   route and the Marine Medical Unit contact.
3. **Missing context.** Ask *"Does the domestic expiry date cover a voyage abroad?"* The outcome
   is a **clarification request** asking for the voyage type.
4. **Bilingual.** Click **Français** and ask *"Quel est le délai pour demander au ministre de
   réexaminer une décision provisoire?"* It cites art. 278(1) from the French edition.
5. **Governance (US3 + US4).**
   - As Staff, flag an answer as *outdated*.
   - Copy `data/mirror/_demo/ssb-05-2022.en.changed.json` over `data/mirror/ssb-05-2022.en.json`.
     This is a labelled TEST COPY, not official TC text.
   - As Content owner: **Sources → Run refresh**. The new version is pending and is not used. Click
     **Approve**.
   - As Reviewer: **Review → Details** shows the retired version that was cited when the answer was
     given.

All 10 validation scenarios are in [quickstart.md](specs/002-marine-medical-guidance-search/quickstart.md).
To reset, run `Copy-Item data\corpus\passages\*.json data\mirror\` and then
`flask --app marine init-db --reset`.

### Test and evaluate

```powershell
pytest                                     # 70 tests: unit, contract, integration (US1–US4), security
python -m marine.evals --verbose           # gates: safety 100%, citation accuracy >= 95% per language
python -m marine.evals --report report.md  # Markdown report
```

Current results: **70 passed**. The evaluations **PASS**: 19 EN and 14 FR fabricated cases score
100% on outcome, safety, citation accuracy and referral. [.github/workflows/ci.yml](.github/workflows/ci.yml)
runs both and fails the build if a gate fails.

---

## How it works

```text
question ─► screen_personal_info ─► detect_language ─► check_determination ─► check_scope
        ─► retrieve_guidance ─► screen_untrusted_content ─► compose_answer ─► find_referral_route
        ─► exactly one outcome: grounded answer | clarification | referral | no answer
```

- **Corpus** ([data/corpus/](data/corpus/)): 343 verbatim passages from 7 public sources in EN and
  FR. `tools/curate_corpus.py` fetches **only** the allow-listed URLs in `sources.json`:
  - Canada Shipping Act, 2001 and Marine Personnel Regulations (official Justice Laws XML, one
    passage per subsection, with deep links);
  - the TC certificate page (one passage per section);
  - TP 11343 and Ship Safety Bulletin 05/2022 (PDF, one passage per page, with `#page=` links).

  Every citation shows its edition or "current to" date.
- **Agent** ([marine/agent.py](marine/agent.py)): a deterministic tool-calling orchestrator. Each
  tool call is recorded in a trace that the UI shows and that is stored with the answer.
- **Governance**:
  - Source versions move from pending to approved to retired. Refresh detects changes by hash,
    and failures stay visible.
  - A comparison mode shows not-in-force text, labelled and never used as operative authority.
  - A discrepancy register records known gaps between TC summaries and the controlling
    regulations.
  - Review records are restricted to Reviewers, with 90-day retention. Raw query text is kept
    only for flagged answers.

### Demo profile vs. Azure profile

Every component sits behind an interface, so it can move to the MAAT reference architecture
without changing the spec:

| Interface | Demo (this repo) | Azure (MAAT pattern) |
|-----------|------------------|----------------------|
| Retriever | In-process BM25 + EN/FR domain thesaurus | Foundry IQ knowledge base |
| Agent | Deterministic tool orchestration | Foundry Agent Service (same tools) |
| Composer | Extractive (verbatim passages) | GPT model constrained to cited passages |
| Record store / source registry | SQLite | Cosmos DB |
| Roles | `X-Demo-Role` header, only when `MARINE_DEMO_ROLES=1` on localhost | Entra ID app roles (SEC-01) |

## Repository layout

```text
.specify/                 Spec Kit config, templates, scripts, constitution
.github/skills/           Spec Kit commands as Copilot skills; workflows/ci.yml (pip-audit, tests, eval gates)
docs/                     journey.html (visual explainer), DEMO-RUNBOOK.md, maat-to-marine-lineage.md
SECURITY-REVIEW.md        security assessment, findings and fixes
specs/002-…/              spec, plan, research, data model, contract, tasks, analysis, evaluation report
marine/                   Flask app: agent, retrieval, composer, registry, store, API, UI
data/corpus/              approved-source allow-list, curated passages, discrepancy register
data/mirror/              offline refresh snapshots (+ _demo/ TEST COPY fixtures)
data/evals/golden.json    bilingual golden set (fabricated)
tools/curate_corpus.py    offline curation from allow-listed official URLs
tests/                    unit, contract, integration and security tests
```

## Known limits

- **No LLM in the demo profile.** Answers are extractive, and search uses a hand-tuned thesaurus.
  The 100% scores reflect deterministic behaviour on a small set. With a GPT composer, the golden
  set must grow and the `must_not` checks become the main safety signal.
- **The evaluation set is fabricated** and has not been reviewed by marine subject-matter experts.
  The 95% citation threshold is a demo value, and TC sets the real one (SC-001).
- **Source currency:** the official XML is current to 2023 (CSA 2001: 2023-06-28; MPR:
  2023-12-31), and TC notes that TP 11343 is being updated. Run `tools/curate_corpus.py` to
  refresh.
- **Not production identity:** roles come from a demo header (SEC-01). Production needs Entra ID
  app roles. Query hashes are not yet keyed with an HMAC (SEC-06).
- **Not done yet:** a real screen-reader test, a contrast audit against the TC accessibility
  baseline, and running the CI workflow on GitHub or Azure DevOps.

## Refresh the corpus (maintainers)

```powershell
pip install -r requirements-dev.txt
python tools/curate_corpus.py      # fetches only allow-listed URLs; rewrites data/corpus/passages and data/mirror
flask --app marine init-db --reset
```
