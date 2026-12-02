# Lineage: from MAAT (SpecSuite) to Marine (Spec Kit)

This page answers one demo question: **what did the MAAT work give the Marine work, and where can
you see it?**

```text
MAAT code ──SpecSuite──► MAAT specs + backlog + review notes ──lessons & patterns──►
Marine constitution + spec ──Spec Kit──► Marine Flask app ──tests/evals/security──► verified
```

**What carried over and what did not:**

- **The Marine requirements come from the Marine use-case PDF, not from SpecSuite.**
- What carried over from MAAT is the **pattern** (architecture, interfaces) and the **governance
  lessons** (backlog gates and reviewer corrections).
- None of the MAAT-specific mechanics were reused: SIN tokenization, Protected B controls, GPT-5.1
  PTU sizing, the CPP-D domain. Marine is public-source reference assistance, not case
  adjudication.

---

## 1. What SpecSuite produced for MAAT (code → spec)

Source: [ParthVyas2912/ESDC-MAAT-Demo, branch `specsuite/specs-pm-2026-12-01`, `docs/specsuite/`](https://github.com/ParthVyas2912/ESDC-MAAT-Demo/tree/specsuite/specs-pm-2026-12-01/docs/specsuite)
(private fork; ask for access).

| Artifact | What it is | Demo point |
|----------|-----------|------------|
| `README.md` ("What ran") | Pinned source commit, engine release, model (GPT-5.4), exact `specforge analyze / validate / pm-docs` commands | **Reproducible**: re-run the same commands on the same commit |
| `generated/spec.yaml` | Machine-readable spec of the existing app | 99/99 production functions and 12/12 Flask routes matched an independent AST count |
| `generated/pm-docs/…/Report_PM.md` + 12 capability reports | Native product guide generated from the spec | Specs readable by product owners, not just engineers |
| `PRODUCT-BRIEF.md`, `PRODUCT-BACKLOG.md` | Reviewed brief and **backlog MAAT-01…MAAT-10** with acceptance criteria | Recovered specs become planning input |
| `REVIEW-NOTES.md` | Native readiness **`partial`**, 56 gap findings, and a table of corrections to AI-generated statements | **AI-generated specs need human review**, which became a Marine constitution rule |

---

## 2. What carried into Marine

### 2a. MAAT backlog gates → Marine rules, code and tests

| MAAT backlog item (SpecSuite output) | Became, in Marine | Where to see it |
|---|---|---|
| **MAAT-01** Distinguish demo, live and unavailable capabilities | Every answer carries the label "Reference assistance – not a decision". The role selector is marked "demo-only stand-in for Entra ID". Demo fixtures are labelled **TEST COPY**. | [i18n.py](../marine/i18n.py) `LABEL`; [index.html](../marine/templates/index.html); `data/mirror/_demo/` |
| **MAAT-02** Define human decision ownership | Constitution **Principle II (non-negotiable)**: never clear, assess or restrict a person. Questions about an individual become a **referral** to the Marine Medical Unit. | [constitution.md](../.specify/memory/constitution.md); [agent.py](../marine/agent.py) `DETERMINATION`; `test_individual_determination_is_referred_never_cleared` |
| **MAAT-03** Access and case isolation; *"caller-supplied identity metadata is not accepted as proof of authorization"* | Three roles (Staff, Content Owner, Reviewer) enforced server-side with 403s. The demo `X-Demo-Role` header **is** caller-supplied identity, the exact anti-pattern MAAT-03 warns against. The [security review](../SECURITY-REVIEW.md) flags it and it is gated behind a demo-only switch. | [api.py](../marine/api.py) `require_role`; `test_review_records_are_reviewer_only`, `test_only_content_owner_can_manage_sources`; [SECURITY-REVIEW.md](../SECURITY-REVIEW.md) |
| **MAAT-04** Privacy and traceability behaviour | **Principle V** (no personal information): a personal-information screen runs before retrieval and storage. **Principle VII** (traceable): each answer stores cited version IDs, the tool trace and the configuration. Retention is 90 days. | [pii.py](../marine/pii.py); [store.py](../marine/store.py) `save_answer`, `purge`; `test_personal_information_is_not_answered_or_stored`, `test_purge_after_retention_window` |
| **MAAT-05** Document lifecycle without *"silently switching back to fixture data"* | **US3 source lifecycle**: a change becomes **pending** and is never auto-promoted. Approval retires the old version. | [registry.py](../marine/registry.py) `refresh`, `approve`; `test_changed_source_is_pending_and_not_used_until_approved` |
| **MAAT-06** Grounded chat; *"empty or failed retrieval… agreed user-visible outcomes"* | Exactly **four outcomes**. A failed search returns **no answer** and is never presented as a finding. Every citation is verbatim and opens to its source section or page. | [composer.py](../marine/composer.py) `has_grounding`; `test_failed_search_is_no_answer_not_a_finding`, `test_pdf_only_fact_has_page_locator_and_page_link` |
| **MAAT-07** Stage completion and failures understandable | A failed refresh records the reason and last success time, and the source is marked **stale** on every citation. | `test_failed_refresh_is_visible_with_reason_and_last_success`, `test_corrupt_snapshot_fails_verification` |
| **MAAT-08** Translation is assistance; *"original text remains available"* | **Principle IV**: legal text is **never machine-translated**. Answers cite official same-language editions, and any fallback to the other language is labelled. | `test_french_question_gets_french_answer_and_citations`, `test_language_fallback_is_labelled` |
| **MAAT-09** Liveness ≠ readiness; *"label strings are not deployment verification"* | `/healthz` is documented as liveness only. Hosting, residency and capacity stay **open** in the constitution and NFR-004 rather than being claimed. | [constitution.md](../.specify/memory/constitution.md) "Platform and Engineering Constraints" |
| **MAAT-10** *"Release approval considers evidence, not generated-spec completeness scores"* | **Principle VIII**: evaluation gates (safety 100%, citation accuracy ≥ 95% per language) **block release** in CI. | [evals.py](../marine/evals.py); [ci.yml](../.github/workflows/ci.yml); [evaluation-report.md](../specs/002-marine-medical-guidance-search/evaluation-report.md) |

### 2b. SpecSuite review-note lessons → Marine engineering practices

| Lesson from MAAT `REVIEW-NOTES.md` | Marine practice |
|---|---|
| The generated PM guide described a **search** endpoint as **indexing** | Contract first: [openapi.yaml](../specs/002-marine-medical-guidance-search/contracts/openapi.yaml), with contract tests in `tests/contract/` |
| Metrics were **seeded values**, not measurements | No seeded metrics. The evaluation report is produced by actually running the gates. |
| *"Coverage is not correctness"* (completeness score 100, readiness `partial`) | `/speckit-analyze` coverage is necessary but not enough, so behaviour is proven by 70 tests and bilingual evaluations |
| Generated checkboxes are *"draft suggestions, not executed tests"* | Tasks were marked `[X]` only after their tests passed |
| *"No generated report was silently rewritten to hide errors"* | Corrections are recorded as amendments in [research.md](../specs/002-marine-medical-guidance-search/research.md) (for example the withdrawn heuristic "controlling provision" label) |

### 2c. MAAT architecture → Marine interfaces

| MAAT component (as built) | Marine interface (demo) | Azure equivalent when promoted |
|---|---|---|
| `app/repositories/search.py` + Foundry IQ (`kb-maat-assist`) | `Retriever` (BM25) | Foundry IQ knowledge base over the approved corpus |
| `app/services/agent.py` (tool calling) | `Agent` (deterministic tools + trace) | Foundry Agent Service with the same 8 tools |
| `app/services/rag.py` (GPT-5.1 grounded summary) | `Composer` (extractive) | GPT model constrained to cited passages |
| `app/repositories/cosmos.py` (Evidence Objects, interactions) | `RecordStore` (SQLite) | Cosmos DB `answers` / `feedback` |
| `ingest_foundryiq.py` (OCR → PII → chunk → index) | `tools/curate_corpus.py` (allow-listed XML/HTML/PDF → passages) | Indexer pipeline over the approved SharePoint or Blob library |
| `app/services/pii.py` (SIN tokenizer) | `marine/pii.py` (reject, do not store) | Same principle; no tokenization needed because there is no case data |

---

## 3. Closing the loop (optional next step)

Run SpecSuite against **this** repo and compare its generated spec with
[spec.md](../specs/002-marine-medical-guidance-search/spec.md). Every FR should be found in the
code, and anything missing or extra is drift. That turns the story into a full round trip:
**code → spec → code → spec**.
