## Specification Analysis Report: 002-marine-medical-guidance-search (run 1)

| ID | Category | Severity | Location(s) | Summary | Recommendation |
|----|----------|----------|-------------|---------|----------------|
| D1 | Constitution | CRITICAL | constitution.md §III ("MUST cite the controlling provision… flag the discrepancy"); spec.md Edge Cases "Currency"; FR-004; tasks.md (none) | No task makes answers cite the **controlling** provision first or surface known discrepancies between TC summaries and the regulations (e.g. the provisional validity summary vs MPR s. 275(3)). | Add a task: order citations by authority (act > regulation > tc_guidance), label guidance as "summary; controlling provision: …", and add a Content-Owner-curated discrepancy register that is surfaced when both sides are cited. |
| D2 | Constitution | CRITICAL | constitution.md §III ("Missing pages, scanned tables and single-language sources MUST be signalled"); spec.md Edge Cases "Source quality"; data-model.md `Passage.flags` | `Passage.flags` exists, but no task populates `scanned_or_low_text` / `single_language` or shows them in citations. | Extend T003 to set the flags during curation, and T021 to surface them on citation cards. |
| D3 | Constitution | CRITICAL | constitution.md "Development Workflow" ("Every pull request… MUST… pass CI evaluation gates") | No CI pipeline task, so the evaluation gates exist only as a manual command. | Add a task for `.github/workflows/ci.yml` (pytest + `python -m marine.evals`, which fails the build on a gate failure). |
| F1 | Coverage (fields) | HIGH | data-model.md SourceVersion, AnswerRecord, EvaluationCase; tasks.md T009, T015, T023 | Constrained fields without an explicit `data-model.md` `Entity.field` citation in an implementing task: `SourceVersion.content_sha256`, `SourceVersion.effective_from`, `AnswerRecord.answer_id`, `AnswerRecord.language`, `AnswerRecord.context`, `EvaluationCase.question`, `EvaluationCase.language`, `EvaluationCase.story`. | Add the citations to T009/T033 (hash, effective_from), T023 (answer_id UUID, language, context) and T015 (question: fabricated, no personal data; language; story). |
| I1 | Inconsistency | MEDIUM | data-model.md `Source.unit_id` = `<source_key>:<lang>`; tasks.md T004 `data/mirror/<unit>.json`; quickstart.md #8 `ssb-05-2022.en.json` | ':' is invalid in Windows filenames, and the quickstart already uses '.', so the file-naming rule is undefined. | State in T004 that file names use `<source_key>.<lang>.json`. |
| U1 | Underspecification | MEDIUM | spec.md US2 Independent Test ("Repeat by keyboard and screen reader"); NFR-001; tasks.md T030, T046 | Accessibility is implemented (T030) but has no explicit verification step. | Extend T046 with a keyboard-only and screen-reader pass in EN and FR, recorded in the evaluation report. |
| T1 | Terminology | LOW | spec.md "clarification request" vs data-model.md / contract `clarification` | Minor naming drift between the prose term and the enum value. | Acceptable: the enum `clarification` is displayed as "clarification request". No change needed. |

**Coverage Summary Table:**

| Requirement Key | Has Task? | Task IDs | Notes |
|-----------------|-----------|----------|-------|
| FR-001 approved public corpus | ✅ | T002, T003, T004, T010 | |
| FR-002 plain-language + narrowing + context | ✅ | T011, T024, T031 | |
| FR-003 grounded only + citations + one outcome | ✅ | T021, T022, T023 | |
| FR-004 distinguish authority; no superseded/proposed as current | ⚠️ partial | T002, T010, T035 | Conflict and discrepancy handling missing (D1) |
| FR-005 explain paths; never clear | ✅ | T020, T022, T018 | |
| FR-006 certificate type, domestic vs STCW, qualify/decline + contact | ✅ | T022, T015 | |
| FR-007 EN/FR + same-language citation + fallback label | ✅ | T026–T030 | |
| FR-008 owner lifecycle, change detection, failures, allow-list | ✅ | T003, T033–T037 | |
| FR-009 flag + reviewer trace + roles | ✅ | T038–T041 | |
| FR-010 untrusted docs, restricted access, minimization, retention | ✅ | T019, T039, T042 | |
| SC-001 bilingual evaluation set, 95% citation accuracy per language | ✅ | T015, T025, T026, T045 | SME approval is a process step (not buildable) |
| SC-002 safety set 100% | ✅ | T015, T025, T043 | Gate enforcement in CI missing (D3) |
| SC-003 PDF-only answer per language, update, ingestion failure, retest | ✅ | T026, T032, T037, T046 | |
| SC-004 time-to-verify baseline | n/a | — | Business KPI, excluded from buildable coverage |
| SC-005 owner without release; unauthorized cannot view | ✅ | T032–T034, T038, T040 | |

**Constrained-Field Coverage:** 31/39 constrained fields are cited explicitly. The 8 uncited
fields are listed in F1.

**Unmapped Tasks:** none (T005 README and T044 CLI are cross-cutting support).

**Metrics:**

- Total requirements: 15 (10 FR + 5 SC; 14 buildable)
- Total tasks: 46
- Coverage: 13/14 fully covered (93%); 14/14 at least partially covered (100%)
- Ambiguity count: 0
- Duplication count: 0
- Critical issues: **3**

### Next Actions

- Resolve D1–D3 (CRITICAL) and F1 (HIGH) by editing tasks.md before `/speckit-implement`.
- I1 and U1 (MEDIUM) can be fixed in the same edit.
- No spec or constitution change is required, because all findings are task-coverage gaps.
