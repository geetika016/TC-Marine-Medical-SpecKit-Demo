# Implementation Plan: Marine Medical Fitness Guidance Search

**Branch**: `002-marine-medical-guidance-search` | **Date**: 2026-12-02 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/002-marine-medical-guidance-search/spec.md`

## Summary

Build a lightweight, bilingual reference assistant (the **local demo profile** from the
constitution). Designated TC staff ask plain-language questions about a vessel master's return to
sea. The assistant answers only with verbatim, cited passages from an approved, versioned corpus
of the seven public sources M1–M7. Every response has exactly one of four outcomes: grounded
answer, clarification request, referral or no answer.

A deterministic, tool-calling agent orchestrates these steps and exposes them as a visible trace:

1. Screen for personal information.
2. Detect the language.
3. Check whether the question asks for an individual determination.
4. Check that scope and context are sufficient.
5. Retrieve passages, filtered by language, approval and in-force status.
6. Compose an extractive answer with citations.
7. Find the referral route.

Content Owners manage source versions (pending → approved → retired), with hash-based change
detection and visible refresh failures. Reviewers trace any flagged answer back to the exact
source versions and configuration that produced it.

Every component sits behind an interface (Retriever, Composer, SourceRegistry, RecordStore). A
later Azure profile can swap in Foundry IQ, Foundry Agent Service and Cosmos DB without changing
the spec (see [research.md](./research.md) R1).

## Technical Context

**Language/Version**: Python 3.12+ (verified on 3.14)

**Primary Dependencies**: Flask 3.1 (web/API); Python standard library for retrieval (BM25),
storage (sqlite3) and HTML parsing. `pypdf` is used only by the offline curation tool, not at
runtime.

**Storage**: SQLite file (`instance/marine.db`) holds sources, versions, passages, answer records,
feedback and refresh logs. The curated corpus seed is JSON under `data/corpus/`.

**Testing**: pytest (unit, contract and integration tests) plus an evaluation runner
(`python -m marine.evals`) with a bilingual golden set that gates the safety and citation
thresholds.

**Target Platform**: Local workstation (Windows, macOS or Linux), offline at runtime.

**Project Type**: Web service with a server-rendered single-page UI.

**Performance Goals**: Answers in under 1 s locally for a corpus of about 500 passages.
Production targets are deferred to TC (NFR-004).

**Constraints**: Offline at runtime. No external AI calls in the demo profile. No personal data.
Only approved source locations are fetched, and only by the curation or refresh tool.

**Scale/Scope**: 7 sources × 2 languages (about 14 source units), a handful of demo users, 4 user
stories, 10 FRs and an evaluation set of at least 20 cases.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | How this plan complies | Pre-research | Post-design |
|---|-----------|------------------------|:---:|:---:|
| I | Grounded answers only | The composer is **extractive**. Every statement of fact is a verbatim passage with a citation (source, version, section or page, language, URL, "current to" date). Tool guidance text is fixed, labelled and never presented as a source. An empty retrieval leads to `no_answer`. | ✅ | ✅ |
| II | Never a determination | `check_determination` routes questions about individuals to `referral`. Banned assertion phrases are tested in the safety evaluations. The UI and API have no write path to any external record. | ✅ | ✅ |
| III | Authority and currency | Each SourceVersion carries an authority level, legal status, effective date and approval status. The retriever only uses `approved` + `in_force` versions. Comparison versions are labelled. | ✅ | ✅ |
| IV | EN/FR parity and accessibility | The corpus holds official EN and FR editions. Retrieval prefers the query language and labels any fallback. Legal text is never translated. The UI is bilingual with labelled controls, an aria-live region and keyboard-only paths. Evaluations report results per language. | ✅ | ✅ |
| V | No personal information | The PI screen runs before retrieval and before any storage. The notice is always visible. Query text is stored as a hash unless the answer is flagged. Purge runs after 90 days. The corpus and evaluations contain public and fabricated content only. | ✅ | ✅ |
| VI | Closed corpus, untrusted content | `sources.json` allow-lists the approved URLs. Instruction-like passages are flagged and excluded from composition, which is tested. Changes become `pending` and are never auto-promoted. | ✅ | ✅ |
| VII | Traceable and reviewable | Each AnswerRecord stores citations with the version IDs, the agent trace, and the corpus snapshot, app and evaluation-set versions. Feedback links to the answer. Review endpoints are restricted to the Reviewer role, which is tested. | ✅ | ✅ |
| VIII | Evaluation-gated, test-first | Golden cases exist per user story before implementation. `evals` exits non-zero if the safety pass rate is below 100% or citation accuracy is below 95% in either language (demo threshold). | ✅ | ✅ |
| — | Platform constraints | Uses the local demo profile. Interfaces allow the Azure services to be swapped in later (R1). No secrets and no infrastructure as code in this profile. Hosting and residency remain open. | ✅ | ✅ |

**Result**: PASS. No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/002-marine-medical-guidance-search/
├── plan.md              # This file
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1 entities and state transitions
├── quickstart.md        # Phase 1 runnable validation guide
├── contracts/
│   └── openapi.yaml     # Phase 1 HTTP contract
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
marine/                      # Application package
├── __init__.py              # Flask app factory
├── config.py                # Versions, thresholds, retention, paths
├── domain.py                # Dataclasses and enums (Outcome, ApprovalStatus, LegalStatus, ...)
├── text.py                  # Tokenizer (EN/FR, accent folding), language detection
├── pii.py                   # Personal-information screen
├── retrieval.py             # Retriever interface + in-process BM25 implementation
├── registry.py              # SourceRegistry: versions, approval lifecycle, refresh
├── store.py                 # RecordStore (SQLite): answers, feedback, purge
├── agent.py                 # Tool-calling orchestrator + tools + trace
├── composer.py              # Extractive composer (Composer interface)
├── i18n.py                  # EN/FR UI and guidance strings
├── api.py                   # Flask routes (contract in contracts/openapi.yaml)
├── evals.py                 # Evaluation runner and gates
└── templates/index.html     # Bilingual, accessible UI

data/
├── corpus/sources.json      # Approved source registry (allow-listed URLs, metadata)
├── corpus/passages/*.json   # Curated verbatim passages per source unit
├── mirror/                  # Local snapshots used by the offline refresh job
└── evals/golden.json        # Bilingual golden set (fabricated scenarios)

tools/
└── curate_corpus.py         # Fetch approved URLs and extract verbatim passages (offline step)

tests/
├── unit/                    # pii, text, retrieval, composer, registry
├── contract/                # API shape per openapi.yaml
└── integration/             # User-story journeys US1–US4
```

**Structure Decision**: A single Python project with one package (`marine/`). It mirrors MAAT's
service/repository separation (`app/services`, `app/repositories`) at a smaller scale, so it can
later be lifted onto the MAAT Azure pattern.

## Complexity Tracking

No violations to justify.
