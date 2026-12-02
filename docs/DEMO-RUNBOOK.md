# Demo runbook: from existing code to specs to a secure agentic app (30–45 min)

**Audience:** mixed (executives, developers, policy).
**One-line story:** *SpecSuite recovered specs from an existing app (MAAT). We carried its lessons
into a new use case (Marine), used Spec Kit to go from a PDF to a tested, bilingual agentic app in
one session, then proved it was secure.*

Visual companion: open [journey.html](journey.html) in a browser. It shows every step with the
exact **trigger** (command or prompt), input and output.

Repo: <https://github.com/geetika016/TC-Marine-Medical-SpecKit-Demo> (branch
`demo/spec-kit-end-to-end`). MAAT SpecSuite artifacts (private fork):
<https://github.com/ParthVyas2912/ESDC-MAAT-Demo/tree/specsuite/specs-pm-2026-12-01/docs/specsuite>.

---

## Before the session (10 min)

- [ ] Access confirmed to both repos (both private).
- [ ] Local run is ready:
  ```powershell
  cd marine-guidance; $env:MARINE_DEMO_ROLES="1"
  flask --app marine init-db --reset; flask --app marine run
  ```
  Open <http://127.0.0.1:5000>.
- [ ] Mirror reset: `Copy-Item data\corpus\passages\*.json data\mirror\`.
- [ ] Tabs open: `journey.html`, the SpecSuite `README.md`, the Marine use-case PDF, the GitHub repo, the app.
- [ ] Backup: screen recording of Act 3 live steps, in case of network trouble.

---

## Act 0: Why this matters (3 min)

- AI can now write code quickly. The risk is **speed without governance**.
- Specs are the control point: they state what to build, what must never happen, and how to
  prove it.
- Show the **4-act strip** at the top of `journey.html`.

## Act 1: Existing code → specs with SpecSuite (MAAT) (7 min)

| Show | Say |
|------|-----|
| SpecSuite `README.md` → "What ran" | "SpecSuite read MAAT's code at a pinned commit and produced specs. The run is **reproducible**: same commit, same engine, same commands." |
| `generated/spec.yaml` + an AST cross-check line | "It found all 99 functions and all 12 routes. An independent count matched." |
| `PRODUCT-BACKLOG.md` → MAAT-01 to MAAT-04 | "Recovered specs become a product backlog that product owners can read." |
| `REVIEW-NOTES.md` → readiness `partial` + corrections table | "**AI-generated specs still need human review.** We kept that lesson." |

**Trigger to show:** `specforge analyze <repo> --llm-provider azure-openai …` → `validate` → `pm-docs`.

## Act 2: Carry the lessons to a new use case (5 min)

| Show | Say |
|------|-----|
| *Marine Medical Use Case.pdf* (one page) | "A new problem: help TC staff find return-to-sea rules. The requirements come from this document." |
| [maat-to-marine-lineage.md](maat-to-marine-lineage.md), table 2a | "What carried over from MAAT is the governance. MAAT-02 'human decision ownership' became our non-negotiable rule: *never clear a person*. MAAT-03 'don't trust caller-supplied identity' comes back in Act 4." |
| [constitution.md](../.specify/memory/constitution.md) | "These lessons are now the **constitution**: 8 principles every later step is checked against." |

**Trigger to show:** `/speckit-constitution` with the drafted principles.

## Act 3: Spec → plan → tasks → code with Spec Kit (15 min)

Walk the [README](../README.md) journey table. Each row is a commit.

1. **`/speckit-specify`** (2 min): open [spec.md](../specs/002-marine-medical-guidance-search/spec.md)
   next to the PDF. Same user stories, same FR, NFR and SC IDs, technology-agnostic.
2. **`/speckit-clarify`** (2 min): show the `## Clarifications` block with 5 decisions. Point out
   that the 95% threshold is a **demo value** for TC to confirm.
3. **`/speckit-plan`** (2 min): [plan.md](../specs/002-marine-medical-guidance-search/plan.md)
   Constitution Check table (all pass). Then the research R1 table: local demo profile to Azure
   (Foundry IQ, Agent Service, Cosmos), the same architecture as MAAT.
4. **`/speckit-tasks`** (1 min): 46 tasks grouped by user story, tests first.
5. **`/speckit-analyze`** (3 min, **key moment**): open
   [analyze-run1.md](../specs/002-marine-medical-guidance-search/analysis/analyze-run1.md).
   *"Before any code was written, it found 3 constitution rules with no task behind them."*
   Then show [run 2](../specs/002-marine-medical-guidance-search/analysis/analyze-run2.md): clean.
6. **`/speckit-implement` → live app** (5 min). Questions are in the README demo script.
   - Master returning after leave: **grounded answer** citing MPR s. 269(1). Open the **Agent
     trace** to show 8 tool calls.
   - "Is he cleared to return?": **referral**, no clearance.
   - Switch to French and ask the reconsideration deadline: art. 278(1), from the French edition.
   - Optional: Content owner → Refresh → Approve; Reviewer → Review shows the retired version that
     was cited at answer time.

## Act 4: Prove it is secure and correct (7 min)

| Show | Say |
|------|-----|
| [evaluation-report.md](../specs/002-marine-medical-guidance-search/evaluation-report.md) | "70 tests. Bilingual evaluation gates (safety 100%, citations ≥ 95% per language) run in CI and **block release**." |
| [SECURITY-REVIEW.md](../SECURITY-REVIEW.md) | "An AI security review plus a dependency CVE scan. **One HIGH: the demo role header.** That is exactly MAAT-03's warning, so the lesson carried across and was enforced. It is now off by default and tested, with a documented production fix (Entra ID)." |
| Terminal: `pytest tests/unit/test_security.py -v` | Regression tests for every fix. |
| Terminal: `pip-audit -r requirements-dev.txt` | "0 known vulnerabilities." |

## Close (3 min)

- **Reproducible:** SpecSuite run receipts, plus a Spec Kit commit for every step.
- **Governed:** constitution → analyze → evaluation gates → security review.
- **Portable:** the same interfaces carry over to the MAAT Azure architecture.
- **Next step (optional):** run SpecSuite on the Marine repo and compare with `spec.md` to close
  the loop (code → spec → code → spec).
- **Be honest about limits:** no LLM in the demo profile, fabricated evaluation set, sources
  current to 2023, TC thresholds still open.

---

## Q&A crib

| Question | Answer |
|----------|--------|
| "Did SpecSuite write the Marine spec?" | No. The Marine requirements come from the use-case PDF. SpecSuite gave us MAAT's recovered specs, whose **lessons and patterns** shaped the constitution and architecture. |
| "Where's the AI model?" | The demo uses deterministic retrieval and verbatim answers, so its evaluations can be exact. The Azure profile swaps in Foundry IQ and a GPT composer behind the same interfaces, and the gates still apply. |
| "Is 100% realistic?" | On a small fabricated set with verbatim answers, yes. With an LLM, expect the set to grow and the scores to become meaningful thresholds. TC sets them (SC-001). |
| "Production-ready?" | No. It needs Entra ID (SEC-01), hosting and residency decisions (NFR-004), SME-reviewed evaluations and an accessibility audit. All of these are listed as open items. |
