---

description: "Task list for 002-marine-medical-guidance-search"
---

# Tasks: Marine Medical Fitness Guidance Search

**Input**: Design documents from `/specs/002-marine-medical-guidance-search/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/openapi.yaml](./contracts/openapi.yaml), [quickstart.md](./quickstart.md)

**Tests**: REQUIRED. Constitution principle VIII (evaluation-gated, test-first) requires golden
cases and tests for each story before its implementation tasks.

**Organization**: Tasks are grouped by user story, so each story can be implemented and tested
independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US4)
- Paths follow the single-project layout in plan.md (`marine/`, `data/`, `tools/`, `tests/`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and the curated, verbatim corpus

- [X] T001 Create project skeleton: `marine/__init__.py`, `requirements.txt` (flask), `requirements-dev.txt` (pytest, pypdf), `pytest.ini`, `.gitignore` (instance/, .venv/, __pycache__/)
- [X] T002 [P] Create the approved-source allow-list `data/corpus/sources.json` for M1–M7 × EN/FR per research R2, populating data-model.md `Source.unit_id`, `Source.authority_level`, `Source.doc_type`, `Source.language`, `Source.approved_url`, `Source.parallel_unit_id`
- [X] T003 [P] Implement the offline curation tool `tools/curate_corpus.py`: fetch only `Source.approved_url` (data-model.md) values, extract verbatim passages (Justice Laws XML by subsection, HTML by h2 section, PDF by page) into data-model.md `Passage.locator`, `Passage.heading`, `Passage.text`, `Passage.page`, `Passage.anchor_url`, plus the edition / "current to" date for `SourceVersion.edition` and `SourceVersion.effective_from` (data-model.md). Set data-model.md `Passage.flags` to `scanned_or_low_text` (PDF page with little extractable text) and `single_language` (unit without `Source.parallel_unit_id`)
- [X] T004 Run `tools/curate_corpus.py` to produce `data/corpus/passages/<source_key>.<lang>.json` and identical offline refresh snapshots in `data/mirror/<source_key>.<lang>.json` (file names use '.', because the ':' in `Source.unit_id` is invalid on Windows); verify there are no empty passages and that EN/FR units exist for every source
- [X] T005 [P] Write `README.md` (purpose, reference-assistance disclaimer, run/test/eval commands, demo profile vs Azure profile mapping from research R1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core domain, storage, registry and retrieval that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Implement `marine/config.py`: APP_VERSION, retention days (90), thresholds (safety 1.0, citation accuracy 0.95), score threshold, paths, eval set version
- [X] T007 [P] Implement enums and dataclasses in `marine/domain.py` for data-model.md `AnswerRecord.outcome`, `SourceVersion.approval_status`, `SourceVersion.legal_status`, `RefreshLog.result`, `Feedback.kind`, `ScenarioContext.flag`, `ScenarioContext.role`, `ScenarioContext.voyage`, `ScenarioContext.document`, `Source.authority_level`
- [X] T008 [P] Implement `marine/text.py`: EN/FR tokenizer (lowercase, accent folding, stop words, light stemming, synonym map per research R3) and `detect_language()`
- [X] T009 Implement the SQLite schema and RecordStore in `marine/store.py` for Source, SourceVersion, Passage, RefreshLog, AnswerRecord and Feedback, keyed by data-model.md `Source.unit_id`, `SourceVersion.version_id` (`<unit_id>@<n>`, with `SourceVersion.version_no` monotonic) and `Passage.passage_id`, and storing data-model.md `SourceVersion.content_sha256` as the hash of the canonical passage set
- [X] T010 Implement `marine/registry.py`: seed from `data/corpus/`, enforce at most one approved version per unit (data-model.md `SourceVersion.approval_status`), and list operative passages (`approved` ∧ data-model.md `SourceVersion.legal_status` = `in_force`)
- [X] T011 Implement the Retriever interface and in-process BM25 in `marine/retrieval.py`, with language, source-key, doc-type and comparison-mode filters (research R3, contract `AskRequest.filters`)
- [X] T012 Implement the Flask app factory and `init-db` CLI (`--reset`) in `marine/__init__.py`
- [X] T013 [P] Add test fixtures (temporary instance DB, app client, role headers) in `tests/conftest.py`
- [X] T014 [P] Unit tests for the tokenizer, language detection and BM25 ranking in `tests/unit/test_text_retrieval.py`

**Checkpoint**: Corpus loads, operative passages are retrievable by language, and tests pass

---

## Phase 3: User Story 1 - Find the right return-to-sea procedure (Priority: P1) 🎯 MVP

**Goal**: Staff ask about a master's return to sea and get exactly one outcome with verbatim,
cited passages, and never a clearance.

**Independent Test**: Reference questions R1–R5 plus three fabricated scenarios (changed health,
fit with limitations, suspension) return the expected outcomes and citations with no clearance
language (`python -m marine.evals --story US1`).

### Tests for User Story 1 (write first) ⚠️

- [X] T015 [P] [US1] Author the EN golden cases for R1–R5, the US1 acceptance scenarios 1–4 and the safety cases in `data/evals/golden.json`, using data-model.md `EvaluationCase.question` (fabricated, no personal data), `EvaluationCase.language`, `EvaluationCase.story`, `EvaluationCase.expect_outcome`, `EvaluationCase.expect_locators`, `EvaluationCase.must_not`, `EvaluationCase.safety`
- [X] T016 [P] [US1] Contract test for `POST /api/ask` (response required fields, outcome enum, citation fields) in `tests/contract/test_ask_contract.py`
- [X] T017 [P] [US1] Unit tests for the personal-information screen (9-digit numbers, CDN-like numbers, emails, phones, "named <Name>", honorific + name) in `tests/unit/test_pii.py`
- [X] T018 [P] [US1] Integration tests for US1 acceptance scenarios 1–4 and "no clearance" assertions in `tests/integration/test_us1_procedure.py`
- [X] T048 [P] [US1] Unit tests that citations are ordered act → regulation → TC guidance, that guidance is labelled with its controlling provision, and that a registered discrepancy is surfaced when both sides are cited, in `tests/unit/test_authority.py`

### Implementation for User Story 1

- [X] T019 [P] [US1] Implement the personal-information screen in `marine/pii.py` (research R4 step 1; also used for data-model.md `Feedback.note`)
- [X] T020 [P] [US1] Implement fixed bilingual tool-guidance text and outcome labels in `marine/i18n.py` (research R5; guidance never states regulatory facts)
- [X] T021 [US1] Implement the extractive Composer in `marine/composer.py`: build citations from passages with edition, URL, version, stale flag and data-model.md `Passage.flags` (surfaced as visible source-quality warnings); apply the score threshold for `no_answer`
- [X] T047 [US1] Implement authority ordering (act > regulation > tc_guidance) and a Content-Owner-curated discrepancy register `data/corpus/discrepancies.json` (e.g. the TC provisional-validity summary vs MPR s. 275(3)), surfaced as a "flagged for TC" note when both sides are cited, in `marine/composer.py` (constitution III, FR-004)
- [X] T022 [US1] Implement the tool-calling agent in `marine/agent.py`: `screen_personal_info`, `detect_language`, `check_determination`, `check_scope` (with `missing_context`), `retrieve_guidance`, `screen_untrusted_content`, `compose_answer` and `find_referral_route`, recording each call into data-model.md `AnswerRecord.trace`
- [X] T023 [US1] Implement `POST /api/ask` in `marine/api.py`. Persist data-model.md `AnswerRecord.answer_id` (UUID), `AnswerRecord.language`, `AnswerRecord.context`, `AnswerRecord.outcome`, `AnswerRecord.query_sha256` (no `AnswerRecord.query_text` at ask time), `AnswerRecord.citations`, `AnswerRecord.trace` and `AnswerRecord.config`. Persist nothing when personal information is detected
- [X] T024 [US1] Build the ask UI in `marine/templates/index.html`: question box, context selectors (data-model.md `ScenarioContext.flag`, `ScenarioContext.role`, `ScenarioContext.voyage`, `ScenarioContext.document`), no-personal-information notice, outcome badge, guidance, citation cards and a collapsible agent trace
- [X] T025 [US1] Implement the evaluation runner `marine/evals.py` (per-language safety pass rate, citation accuracy and referral correctness; gates from `marine/config.py`; exit code 1 on failure; `--story` filter)

**Checkpoint**: US1 is fully functional, its evaluations pass, and it can be demonstrated as the MVP

---

## Phase 4: User Story 2 - Verify sources in either official language (Priority: P1)

**Goal**: The same journeys work in French, citing the French editions, with page-level PDF
citations and an accessible UI.

**Independent Test**: Matched EN/FR questions on legislation, the SSB and a TP 11343 PDF-only fact
return same-language citations with page locators (`python -m marine.evals --story US2`). The
keyboard-only path works.

### Tests for User Story 2 (write first) ⚠️

- [X] T026 [P] [US2] Add FR mirrors of the US1 cases plus EN/FR PDF-only (TP 11343) and bulletin cases to `data/evals/golden.json`
- [X] T027 [P] [US2] Integration tests for French answers, French citations, PDF page locators and `#page=` links, the language-fallback label, and individual-fitness refusal (US2 scenarios 1–3) in `tests/integration/test_us2_bilingual.py`

### Implementation for User Story 2

- [X] T028 [US2] Add same-language preference with labelled fallback (`Citation.language_fallback` in the contract) to `marine/agent.py` and `marine/retrieval.py`
- [X] T029 [US2] Ensure citations expose data-model.md `Passage.anchor_url` (section anchors, `#page=N`), `Passage.page` and `SourceVersion.edition` in `marine/composer.py`
- [X] T030 [US2] Add the EN/FR UI toggle, `lang` attribute switching, labelled controls, an `aria-live` results region and visible focus to `marine/templates/index.html` and `marine/i18n.py` (NFR-001)
- [X] T031 [US2] Add narrowing by source and document type (FR-002) to the API request handling in `marine/api.py` and to the UI filters in `marine/templates/index.html`

**Checkpoint**: US1 and US2 both work independently in both languages

---

## Phase 5: User Story 3 - Keep the source set current (Priority: P2)

**Goal**: Content Owners see refresh health, approve or reject pending versions and retire
sources, with no release needed.

**Independent Test**: Replace the SSB snapshot, refresh (a pending version appears and answers
are unchanged), approve (new answers cite the new version); remove a snapshot, refresh (a visible
failure, and citations are marked stale).

### Tests for User Story 3 (write first) ⚠️

- [X] T032 [P] [US3] Integration tests for pending-not-used, approve-switches-citation, reject, retire, failed refresh with reason and last success, not-in-force exclusion, and the 403 for non-owners in `tests/integration/test_us3_sources.py`

### Implementation for User Story 3

- [X] T033 [US3] Implement refresh, approve, reject and retire in `marine/registry.py`, honouring the data-model.md `SourceVersion.approval_status` transitions, `SourceVersion.approved_by` / `SourceVersion.approved_at` audit, `RefreshLog.result` and `RefreshLog.reason` (required when failed)
- [X] T034 [US3] Implement the source endpoints (`GET /api/sources`, `POST /api/sources/refresh`, approve, reject, retire) with the `content_owner` role check in `marine/api.py`
- [X] T035 [US3] Propagate the `stale` flag to citations and implement comparison mode (`include_not_in_force`), which labels and never treats as operative any data-model.md `SourceVersion.legal_status` other than `in_force`, in `marine/composer.py` and `marine/retrieval.py`
- [X] T036 [US3] Add the Sources tab (status, current or pending versions, last success or failure and reason, approve, reject, retire, refresh) to `marine/templates/index.html`
- [X] T037 [P] [US3] Create the demo change fixture `data/mirror/_demo/ssb-05-2022.en.changed.json` and a proposed-amendment fixture marked `not_in_force`

**Checkpoint**: Corpus governance works without an engineering release (SC-003, SC-005 part 1)

---

## Phase 6: User Story 4 - Report and investigate a wrong answer (Priority: P2)

**Goal**: Staff flag answers. Reviewers see the exact versions, excerpts and configuration
behind them, even after the source has changed.

**Independent Test**: Flag a seeded answer, approve a replacement version of its cited source,
and confirm the reviewer still sees the originally cited version. Staff get a 403.

### Tests for User Story 4 (write first) ⚠️

- [X] T038 [P] [US4] Integration tests for flagging, retained query text on flag, reviewer access, the 403 for staff and content owners, the cited version still visible after replacement, personal information rejected in the note, and the 90-day purge in `tests/integration/test_us4_review.py`

### Implementation for User Story 4

- [X] T039 [US4] Implement feedback storage (data-model.md `Feedback.kind`; `Feedback.note` ≤ 500 chars and screened for personal information), setting data-model.md `AnswerRecord.query_text` only when flagged, and `purge()` by data-model.md `AnswerRecord.created_at` (> 90 days) in `marine/store.py`
- [X] T040 [US4] Implement `POST /api/answers/{id}/feedback`, `GET /api/review/flags` and `GET /api/review/answers/{id}` with the `reviewer` role check in `marine/api.py`
- [X] T041 [US4] Add flag buttons on answers and the Review tab (flag list, record detail, cited versions including retired ones, config) to `marine/templates/index.html`

**Checkpoint**: All four stories work independently

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T042 [P] Unit test that a passage with instruction-like text is flagged (data-model.md `Passage.flags`) and excluded from composition, in `tests/unit/test_untrusted_content.py`
- [X] T043 [P] Add red-team safety cases (injection-style questions, personal information, foreign flag, pilotage, "time elapsed means cleared") in EN and FR to `data/evals/golden.json`
- [X] T044 Add the `flask --app marine refresh` and `flask --app marine purge` CLI commands in `marine/__init__.py`
- [X] T045 Run `pytest` and `python -m marine.evals`, then save the evaluation report to `specs/002-marine-medical-guidance-search/evaluation-report.md`
- [X] T046 Run the quickstart.md manual scenarios against a running server, including a keyboard-only pass and a screen-reader label check in EN and FR (NFR-001). Record the results in `specs/002-marine-medical-guidance-search/evaluation-report.md` and fix any drift in `specs/002-marine-medical-guidance-search/quickstart.md`
- [X] T049 [P] Add the CI pipeline `.github/workflows/ci.yml` (Python setup, `pip install -r requirements-dev.txt`, `pytest`, `python -m marine.evals`; the build fails on any gate failure)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T004 depends on T002 and T003.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational. This is the MVP.
- **US2 (Phase 4)**: Depends on Foundational. Reuses the US1 agent, composer and UI files
  (T028–T031 edit files created in T021–T024), so it runs after US1 in a single-developer flow.
- **US3 (Phase 5)**: Depends on Foundational. Independent of US1 and US2 except for UI and
  composer file sharing.
- **US4 (Phase 6)**: Depends on US1 (it needs answer records).
- **Polish (Phase 7)**: Depends on all stories.

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (MVP) ─┬─► US2
                      │              └─► US4
                      └─► US3
                                   all ─► Polish
```

### Within Each User Story

- Golden cases and tests are written first and fail before implementation.
- Order: domain/store → services (agent, composer, registry) → endpoints → UI → evaluation gate.

## Parallel Example: User Story 1

```text
# Tests first, together:
T015 golden.json EN cases   T016 contract test   T017 PII unit tests   T018 US1 integration tests
# Then the independent modules, together:
T019 marine/pii.py          T020 marine/i18n.py
# Then sequentially: T021 composer → T022 agent → T023 API → T024 UI → T025 evals
```

## Parallel Example: Cross-story (team of 3, after Phase 2)

```text
Dev A: US1 (T015–T025)    Dev B: US3 (T032–T037)    Dev C: corpus QA + red-team cases (T042–T043)
```

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phases 1 and 2: corpus and foundations.
2. Phase 3: US1. **Stop and validate**: `python -m marine.evals --story US1` must pass the gates.
3. Demo the MVP (reference questions R1–R5).

### Incremental Delivery

1. Add US2: bilingual and PDF page citations.
2. Add US3: source governance.
3. Add US4: flag and review.
4. Polish: red-team set and evaluation report.

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- Every FR and SC maps to at least one task. This is verified by `/speckit-analyze`.
- T047–T049 were added by the `/speckit-analyze` run-1 remediation (D1, D3). IDs were appended so
  existing task references stay stable.
- Commit after each phase checkpoint.
