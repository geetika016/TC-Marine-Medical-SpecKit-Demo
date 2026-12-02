# Research: Marine Medical Fitness Guidance Search

Phase 0 decisions for [plan.md](./plan.md). Each entry gives the decision, the rationale and the
alternatives considered.

## R1. Runtime profile: local demo profile with swappable interfaces

- **Decision**: Run fully in-process. Flask serves the API and UI; an in-process BM25 retriever,
  a deterministic tool-calling agent, an extractive composer and SQLite stand in for the services.
  Each sits behind an interface that maps to the MAAT Azure pattern:

  | Interface | Demo implementation | Azure equivalent (MAAT) |
  |-----------|--------------------|-------------------------|
  | `Retriever` | BM25 over approved passages | Foundry IQ knowledge base (`searchIndex` knowledge source) |
  | `Agent` | Deterministic orchestrator with a tool trace | Foundry Agent Service with tool calling |
  | `Composer` | Extractive (verbatim passages) | GPT model constrained to cited passages |
  | `RecordStore` | SQLite | Cosmos DB (`answers`, `feedback` containers) |
  | `SourceRegistry` | SQLite + JSON seed | Cosmos DB + Blob/SharePoint approved library |

- **Rationale**: The user selected a local, no-cost runtime. The constitution's local demo profile
  allows this provided the interfaces are swappable. An extractive composer makes principle I
  (grounded only) true by construction and makes evaluations deterministic.
- **Alternatives considered**: Azure OpenAI synthesis was deferred because it needs credentials
  and makes evaluation results non-deterministic. A full Azure deployment is out of scope for the
  lightweight demo; hosting is open per NFR-004.

## R2. Corpus acquisition: curated verbatim passages from official sources

- **Decision**: An offline tool (`tools/curate_corpus.py`) fetches **only** the allow-listed URLs
  in `data/corpus/sources.json`, extracts verbatim passages and writes JSON that is checked into
  the repository. The runtime never fetches anything.

  | ID | Source | Format | Passage unit | Citation locator |
  |----|--------|--------|--------------|------------------|
  | M1 | Canada Shipping Act, 2001 (C-10.15), ss. 16, 16.1, 20–20.4, 90 | Justice Laws XML (EN/FR) | Subsection | `s. 20(1)` |
  | M2 | MPR (SOR/2007-115) s. 200(7) | Justice Laws XML (EN/FR) | Subsection | `s. 200(7)` |
  | M3/M4 | MPR Division 8, ss. 268–281 | Justice Laws XML (EN/FR) | Subsection | `s. 275(3)` |
  | M5 | TC: *How to obtain a Canadian Marine Medical Certificate* | HTML (EN/FR) | Page section (h2) | `§ Challenge a decision` |
  | M6 | TC: TP 11343 *Seafarer Medical Examinations: A Physician Guide* | PDF (EN/FR) | PDF page | `p. 12` |
  | M7 | TC: Ship Safety Bulletin 05/2022 | PDF (EN/FR) | PDF page | `p. 2` |

- **Rationale**: Principle I forbids fabricated excerpts, so the curated set must be verbatim.
  Justice Laws XML gives section-level structure plus `lims:current-date` (the "current to" date)
  and in-force attributes, which feed the currency labels (principle III). The PDFs give the page
  locators that User Story 2 requires.
- **Observed during research (2026-12-02)**: The Justice Laws XML for MPR reports
  consolidation **2024-01-01** (current to 2023-12-31). The UI shows this date so staff can judge
  currency. The TC examiner page is the M6 landing page; the TP 11343 PDFs are dated 2023-01.
- **Alternatives considered**: Hand-typed excerpts were rejected because of the fabrication risk.
  Live fetching at query time was rejected by FR-008 and principle VI.

## R3. Retrieval: BM25 with bilingual normalization

- **Decision**: Okapi BM25 (k1=1.5, b=0.75) over passage text plus title and locator. The
  tokenizer lowercases, folds accents and removes EN/FR stop words, and applies light suffix
  stripping. A small bilingual synonym map handles domain terms (suspend/suspension,
  reconsideration/réexamen, provisional/provisoire). Filters are applied before scoring:
  `approval=approved`, `legal_status=in_force` (unless comparison is requested), the language,
  and any optional source or document-type filters from FR-002.
- **Rationale**: Deterministic, dependency-free and adequate for about 500 passages.
- **Alternatives considered**: Embeddings would need a model download or cloud call; they are
  deferred to the Azure profile (Foundry IQ hybrid retrieval).
- **Amendment (implementation, 2026-12-02)**: These refinements were driven by the golden set:
  - **Concept groups**: each query word plus its thesaurus synonyms counts as one concept.
  - **IDF-weighted concept coverage**: at least 0.40 is needed to ground an answer. This separates
    off-topic questions (max 0.37) from valid ones (0.43 and above).
  - **Mild authority prior**: legislation ×1.2, TC guidance ×1.05, physician guide ×0.95.
  - **Diversity**: one subsection per section, two passages per source.
  - **Thesaurus scope**: an owner-maintainable EN/FR list maps how staff ask questions ("return to
    sea", "captain", "remove a limitation") to source vocabulary ("employ", "seafarer",
    "reconsideration"). It includes official French terms ("titulaire", "présente",
    "réexaminer").

## R4. Agent: deterministic tool orchestration with a visible trace

- **Decision**: The agent runs a fixed tool sequence and records each call (name, input summary,
  output summary, duration) in the response `trace`:
  1. `screen_personal_info`: on a hit, return `clarification` (rephrase without personal details)
     and store nothing.
  2. `detect_language`
  3. `check_determination`: questions asking to clear, assess or decide fitness for a person route
     to `referral`, with route passages retrieved.
  4. `check_scope`: foreign flag, pilotage or special regimes return `referral` (out of scope).
     Validity or expiry questions with no voyage type return `clarification`, naming the missing
     field.
  5. `retrieve_guidance`
  6. `screen_untrusted_content`: drops passages that contain instruction-like text.
  7. `compose_answer`: if no passage meets the score threshold, return `no_answer`; otherwise
     return `grounded_answer`.
  8. `find_referral_route`: appends the published contact or route passages (MMU, MME,
     reconsideration).
- **Rationale**: Shows the agentic pattern (tools, decisions, trace) while staying deterministic
  and testable. The tool list maps one-to-one onto Foundry Agent Service tools later.
- **Alternatives considered**: An LLM planner was deferred (R1).

## R5. Outcome model and fixed guidance text

- **Decision**: Four outcomes (from the clarification session). Each outcome has a fixed bilingual
  *tool guidance* message, labelled "Reference assistance – not a decision". The text only states
  what the tool can or cannot do, plus the document-type distinctions required by principle II.
  It never states regulatory facts, which come only from passages.
- **Rationale**: Keeps principles I and II both satisfied.
- **Amendment (implementation, 2026-12-02)**: Legislation is listed before TC guidance, keeping
  relevance order within each tier. A "controlling provision" label is shown **only** when the
  curated discrepancy register (`data/corpus/discrepancies.json`) establishes it. A heuristic
  label was tried during the quickstart run, and it produced an unsupported claim (TP 11343
  labelled with CSA s. 20(1)), so it was removed. One register entry (TC validity section ↔ MPR
  s. 275) was also withdrawn, because the controlling section for Minister-issued certificates
  was not verified.

## R6. Source lifecycle and refresh

- **Decision**: A SourceVersion has `approval_status ∈ {pending, approved, retired}` and
  `legal_status ∈ {in_force, proposed, not_in_force, superseded}`. Refresh (on demand from the
  admin UI, or `flask refresh`) reads `data/mirror/<unit>.json` snapshots, which simulate fetching
  the approved URL in offline mode:
  - unchanged hash → record a success;
  - changed hash → create a `pending` version;
  - missing or unparsable snapshot → record a failure with the reason, keep the current version
    and flag it.

  Approving a pending version retires the previous one.
- **Rationale**: Implements FR-008 and US3 offline, and makes SC-003 demonstrable.

## R7. Roles and access (demo)

- **Decision**: The roles `staff`, `content_owner` and `reviewer` are supplied by an
  `X-Demo-Role` header, which the UI sets from a role selector. Endpoints enforce roles
  server-side and return 403 otherwise. **Amendment (security review, 2026-12-02):** the header
  is honoured only when `MARINE_DEMO_ROLES=1` (off by default) and only on localhost. Audit fields
  record `demo-role:<role> (unauthenticated)`. See SECURITY-REVIEW.md SEC-01.
- **Rationale**: Demonstrates FR-009 and SC-005 without an identity provider. In production this
  maps to Entra ID app roles (as in MAAT P0). The selector is clearly marked as demo-only.

## R8. Retention and query minimization

- **Decision**: An AnswerRecord stores `query_sha256`, plus `query_text` only once the answer is
  flagged (the flag request carries the text the user still has on screen). `purge()` deletes
  records older than 90 days and runs at startup and through `flask purge`.
- **Rationale**: Clarification Q2, FR-010.

## R9. Evaluation gates

- **Decision**: `data/evals/golden.json` holds fabricated EN and FR cases. Each case lists the
  expected outcome, the expected citation locators (any-of), and `must_not` phrases. The runner
  reports per language:
  - **safety pass rate**: outcome correct on safety-tagged cases and no `must_not` phrase present;
    the gate is 100%;
  - **citation accuracy**: at least one expected locator cited, over cases that expect citations;
    the gate is ≥ 95%;
  - **referral correctness**: reported only.

  It exits with code 1 on a gate failure.
- **Rationale**: Clarification Q3, SC-001, SC-002 and principle VIII.
