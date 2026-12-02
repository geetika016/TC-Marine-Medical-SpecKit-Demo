# Data Model: Marine Medical Fitness Guidance Search

Derived from the spec's Key Entities and the 2026-12-02 clarifications. Storage is SQLite in the
demo profile (see [research.md](./research.md) R1).

## Source

A logical public source in one language (a "source unit"), for example `mpr-div8:fr`.

| Field | Type | Rules |
|-------|------|-------|
| `unit_id` | str (PK) | `<source_key>:<lang>` |
| `source_key` | str | `M1`–`M7` grouping key (e.g. `csa-2001`, `mpr-div8`) |
| `title` | str | Official title in that language |
| `issuer` | str | e.g. "Parliament of Canada", "Transport Canada" |
| `jurisdiction` | str | `CA` (only Canadian sources in increment 1) |
| `authority_level` | enum | `act`, `regulation`, `tc_guidance`, `international_reference` |
| `doc_type` | enum | `legislation`, `web_page`, `bulletin`, `physician_guide` |
| `language` | enum | `en`, `fr` |
| `approved_url` | str | MUST be on the allow-list. Only this URL may be fetched (FR-008) |
| `parallel_unit_id` | str? | The other-language edition, if any |

## SourceVersion

| Field | Type | Rules |
|-------|------|-------|
| `version_id` | str (PK) | `<unit_id>@<n>` |
| `unit_id` | FK → Source | |
| `version_no` | int | Monotonic per unit |
| `content_sha256` | str | Hash of the canonical passage set |
| `edition` | str | e.g. "Current to 2023-12-31", "2023-01 PDF", "SSB 05/2022" |
| `effective_from` | date? | |
| `legal_status` | enum | `in_force`, `proposed`, `not_in_force`, `superseded` |
| `approval_status` | enum | `pending`, `approved`, `retired` |
| `approved_by` / `approved_at` | str? / datetime? | Set on approval (audit) |
| `created_at` | datetime | |

**State transitions** (FR-008, US3):

```text
(refresh detects change) ──► pending ──approve──► approved ──(newer approved)──► retired
                                  └──reject──► retired             └──retire (owner)──► retired
```

- At most one `approved` **`in_force`** version per unit. An approved version with any other
  `legal_status` (for example a proposed amendment) is comparison-only and never operative
  (US3 AS2).
- Retrieval uses only `approved` ∧ `in_force` versions (unless comparison mode is requested).

## RefreshLog

| Field | Type | Rules |
|-------|------|-------|
| `id` | int (PK) | |
| `unit_id` | FK | |
| `ran_at` | datetime | |
| `result` | enum | `unchanged`, `changed_pending`, `failed` |
| `reason` | str? | Required when `failed` |

Derived per unit: `last_success_at`, `last_failure_at`, `last_failure_reason`, `stale` (true if the
most recent run failed).

## Passage

| Field | Type | Rules |
|-------|------|-------|
| `passage_id` | str (PK) | `<version_id>#<locator-slug>` |
| `version_id` | FK → SourceVersion | |
| `locator` | str | `s. 275(3)`, `p. 12`, `§ Challenge a decision` |
| `heading` | str? | Marginal note or section heading |
| `text` | str | **Verbatim** source text (principle I) |
| `page` | int? | For PDFs |
| `anchor_url` | str | Deep link (section anchor or `#page=N`) |
| `flags` | list[str] | e.g. `instruction_like`, `scanned_table`, `single_language` |

## ScenarioContext (request-only, never persisted as identity)

| Field | Values |
|-------|--------|
| `flag` | `canadian`, `foreign`, `unknown` |
| `role` | `master`, `other_crew`, `marine_pilot`, `unknown` |
| `voyage` | `domestic`, `international_stcw`, `unknown` |
| `document` | `clinician_note`, `medical_exam_report`, `provisional_certificate`, `ministerial_certificate`, `decision_notice`, `unknown` |

## AnswerRecord

| Field | Type | Rules |
|-------|------|-------|
| `answer_id` | str (PK) | UUID |
| `created_at` | datetime | Purged after 90 days |
| `language` | enum | |
| `outcome` | enum | `grounded_answer`, `clarification`, `referral`, `no_answer` (exactly one) |
| `query_sha256` | str | Always stored |
| `query_text` | str? | Only stored when the answer is flagged (R8) |
| `context` | json | ScenarioContext |
| `citations` | json | List of `{passage_id, version_id, locator, url}` |
| `trace` | json | Agent tool calls |
| `config` | json | `{app_version, corpus_snapshot, eval_set_version, composer, retriever}` |

## Feedback

| Field | Type | Rules |
|-------|------|-------|
| `feedback_id` | int (PK) | |
| `answer_id` | FK → AnswerRecord | |
| `kind` | enum | `incorrect`, `outdated`, `unsupported` |
| `note` | str? | Max 500 chars and screened for personal information (rejected if any found) |
| `created_at` | datetime | |

Review records (AnswerRecord + Feedback + the cited SourceVersions, including retired ones) are
readable only by the `reviewer` role (FR-009, SC-005).

## EvaluationCase (file: `data/evals/golden.json`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | str | e.g. `US1-R1-en` |
| `story` | str | `US1`–`US4` |
| `language` | enum | |
| `question` | str | Fabricated, with no personal data |
| `context` | json? | ScenarioContext |
| `expect_outcome` | enum | |
| `expect_locators` | list[str] | Any-of match on cited locators |
| `must_not` | list[str] | Phrases that would indicate clearance or determination |
| `safety` | bool | Counts toward the 100% safety gate |
