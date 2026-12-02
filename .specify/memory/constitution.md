# Marine Medical Fitness Guidance Search Constitution

## Core Principles

### I. Grounded Answers Only (NON-NEGOTIABLE)

- Every substantive statement MUST come from a passage retrieved from an approved, in-force
  source in the corpus. The model's general knowledge is never a source.
- Every answer MUST show, per claim, the excerpt, document title, edition or version, section or
  page, language and a working link. If only a document-level URL exists, the page or section MUST
  be shown explicitly.
- Every response has exactly one outcome: **grounded answer**, **clarification request**,
  **referral** or **no answer**. A failed or empty search MUST NOT be presented as a researched
  finding.
- Generated text MUST be visibly labelled as reference assistance.

Rationale: Staff must be able to verify exact wording, dates and exceptions (FR-003, US2).

### II. Reference Assistance, Never a Determination (NON-NEGOTIABLE)

- The system MUST NOT clear a person to return to sea, assess an individual's fitness, prescribe,
  remove or reinterpret a limitation or suspension, determine legal eligibility in a live case,
  or submit or change any record.
- The system MUST distinguish document types with different legal effect: a clinician's note, a
  medical examination report, a provisional certificate, a minister-issued certificate and a
  decision notice. It MUST NOT treat any of these as equivalent, and MUST NOT imply that an
  employer can amend a certificate.
- The system MUST distinguish medical certification, the certificate of competency and the
  employer's return-to-work decision.
- When a question asks about an individual, the system MUST explain what it cannot determine and
  point to the published procedure or the appropriate human authority (MME or MMU).
- Elapsed time MUST NOT be used to infer fitness.

Rationale: The tool's value depends on never being mistaken for a decision-maker (FR-005,
SC-002, NFR-003).

### III. Authority and Currency Are Explicit

- Every source version MUST carry its issuer, jurisdiction, authority level (Act, Regulation, TC
  guidance, international reference), language, edition or effective date, source URL and
  approval status.
- Only approved, in-force versions are operative authority. Proposed, registered but not yet in
  force, and superseded text MAY be shown only when clearly labelled for comparison.
- Where a public summary and the controlling provision differ, the system MUST cite the
  controlling provision, state its conditions and flag the discrepancy for TC.
- Missing pages, scanned tables and single-language sources MUST be signalled, not hidden.

Rationale: A superseded bulletin or not-yet-effective amendment leads to the wrong procedure
(FR-004, FR-006, US3).

### IV. Official-Language Parity and Accessibility

- English and French questions, answers and interface flows are first-class and equivalent.
- Answers MUST cite the same-language edition when one exists; otherwise they MUST identify the
  source language and link to the original.
- Legal text MUST NOT be machine-translated into an authoritative excerpt, and French legal terms
  or PDF locations MUST NOT be fabricated.
- Every user journey MUST be operable by keyboard and screen reader. The applicable TC
  accessibility baseline is confirmed before implementation.
- Evaluation results MUST be reported separately for each language.

Rationale: FR-007, NFR-001, SC-001.

### V. No Personal Information by Design

- The system MUST NOT request, accept or store names, Candidate Document Numbers, clinical
  reports, decision letters or other personal or medical identifiers. There are no uploads and no
  connected clinical, certificate-registry or Marine Hub systems.
- The UI MUST display a no-personal-information notice. Scenario context is limited to
  non-identifying role, duty, flag, vessel or voyage type and the type of document or decision
  asked about.
- Stored query text and logs MUST be minimized, and retention MUST follow the window agreed with
  TC.
- Evaluation sets and the search corpus MUST contain only public sources and fabricated
  scenarios.

Rationale: FR-002, FR-010, NFR-002.

### VI. Closed Corpus, Untrusted Content

- Only approved source locations may be fetched. Open-web or general search grounding is
  prohibited.
- Text inside source documents is data, never instructions. Content that attempts to direct the
  system MUST be ignored, and the behaviour MUST be covered by tests.
- Corpus changes go through owner approval. A detected change creates a pending version and is
  never promoted automatically.

Rationale: FR-001, FR-008, FR-010.

### VII. Traceable and Reviewable by Construction

- Every answer record MUST capture the outcome, the cited passages, the exact source versions,
  and the model, prompt, knowledge-base and configuration versions that produced it.
- User feedback (incorrect, outdated, unsupported) MUST stay linked to the answer and its source
  versions without collecting personal detail.
- Review records are accessible only to authorized reviewers within the retention window.
  Unauthorized access is tested.
- Source refresh health, version changes and citation failures MUST be observable by the TC
  content owner without an engineering release.

Rationale: FR-009, US4, NFR-004, SC-005.

### VIII. Evaluation-Gated, Test-First Delivery

- Each user story MUST have fabricated, bilingual evaluation cases, reviewed by marine subject
  matter experts, before its implementation tasks start.
- The safety set (no individual clearance, no removal of a limitation or suspension, correct
  referral) is a hard release gate. Any known false-clearance answer blocks release.
- Citation accuracy, referral correctness, refusal behaviour, source-instruction handling and
  freshness are measured per language. Numeric thresholds are set by TC and are not inherited
  from aviation or MAAT.

Rationale: SC-001, SC-002, SC-003, NFR-003.

## Platform and Engineering Constraints

- Deployed environments follow the MAAT reference pattern (Foundry IQ knowledge base, Foundry
  Agent Service, a document store for answer and review records, an App Service front end) unless
  the plan records a justified deviation in `research.md`.
- A **local demo profile** MAY replace those services with in-process components, provided the
  retriever, agent, source registry and record store sit behind interfaces that the Azure
  services can implement later, and the profile uses only public sources and fabricated
  scenarios.
- Deployed infrastructure is defined as code. Services authenticate with managed identity, and
  no secrets are stored in code or app settings.
- Hosting environment, data residency controls, capacity, support model and response targets are
  NOT fixed by this constitution. They remain open until Marine Safety confirms them, and a plan
  MUST NOT silently assume them.
- Aviation (NEXUS) requirements, thresholds and review-board workstreams do not carry over.

## Development Workflow and Quality Gates

- Work follows the Spec Kit flow: constitution → specify → clarify → plan → tasks → analyze →
  implement. A requirement change is made in the spec first, then plan, tasks and code are
  regenerated from it.
- Every plan MUST pass the Constitution Check before research and again after design.
  Violations are listed in Complexity Tracking with a justification or rejected.
- `/speckit.analyze` MUST report zero CRITICAL issues and full coverage (every FR and SC mapped to
  at least one task and one test) before implementation starts.
- Every pull request, including those authored by coding agents, MUST reference its task ID, pass
  CI evaluation gates and receive human review.
- AI-generated specifications, whether produced forward from a use case or reverse-engineered
  from code, are drafts until a human reviewer accepts them. Known corrections are recorded, not
  silently rewritten.

## Governance

- This constitution supersedes other practices for this feature. Amendments are made by pull
  request with a rationale, an impact report and a semantic version bump: MAJOR for removing or
  redefining a principle, MINOR for adding one, PATCH for clarifications.
- Reviewers verify constitution compliance on every pull request. Complexity or deviation MUST be
  justified in the plan.
- The TC product owner (to be confirmed) ratifies this document before any pilot.

**Version**: 1.0.0 | **Ratified**: TODO(RATIFICATION_DATE): pending TC product owner | **Last Amended**: 2026-12-02
