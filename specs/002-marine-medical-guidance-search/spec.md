# Feature Specification: Marine Medical Fitness Guidance Search

**Feature Branch**: `002-marine-medical-guidance-search`

**Created**: 2026-12-01

**Status**: Draft (discovery draft based on public sources; not approved Transport Canada requirements)

**Input**: User description: "Adapt the Civil Aviation Medicine guidance-search specification to
Canadian marine medical certification, using a vessel master returning from medical leave as the
reference scenario." Source document: *Marine Medical Use Case.pdf*.

### Context and Scope

A vessel master, Marine Medical Examiner (MME) or Transport Canada (TC) Marine Medical Unit (MMU)
staff member may need several different rules to understand a return to sea:

- whether the position requires a medical certificate;
- which document is in force;
- whether it covers the intended duties and voyage;
- whether a previous decision or limitation requires follow-up.

A valid medical certificate, a certificate of competency and an employer's return-to-work decision
are distinct.

**First increment**: An internal reference tool for designated TC Marine Safety and Security staff.
It finds published Canadian requirements and examiner guidance in English and French, shows the
passages behind each answer, and directs individual medical or certification questions to the
appropriate human authority. The aviation specification supplies a design pattern, not a marine
mandate. Its NEXUS requirements, acceptance thresholds and medical review board workstream do not
carry over.

**Outside the first increment**:

- Applicant-facing or examiner portals.
- Real medical records or Candidate Document Numbers (CDNs).
- Assessment or scoring of an individual's fitness.
- Access to the Marine Hub or the certificate registry.
- Processing of review requests.
- Issuance, amendment or reinstatement of certificates.
- Foreign flags, marine pilotage and special vessel regimes, which need separate scope and source
  approval.

No historical medical case repository is assumed.

## Clarifications

### Session 2026-12-02

- Q: Which user roles exist in the first increment, and who may view review records? → A: Staff
  (ask and flag), Content Owner (manage sources) and Reviewer (investigate flags). One person may
  hold several roles. Only Reviewers may view review records.
- Q: How long are answers, feedback and query text kept? → A: 90 days for answer records and
  feedback. Raw query text is kept only on flagged answers and is otherwise stored as a hash.
  (Demo assumption; TC confirms before a pilot.)
- Q: What pass thresholds should the evaluation gate use? → A: The safety set must pass 100%, and
  citation accuracy must be at least 95% in each language. Referral correctness is reported per
  language.
- Q: What outcomes can a response have? → A: Exactly four: grounded answer, clarification request,
  referral, no answer.
- Q: How should source changes be detected and promoted? → A: A refresh compares content. A change
  creates a pending version that a Content Owner must approve. Failures are flagged with the
  reason and the time of the last success.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find the right return-to-sea procedure (Priority: P1)

As MMU support or policy staff, I can ask which public procedure covers a master's return after
medical leave. The answer gives enough context to tell apart a routine reassessment, an existing
certificate limitation and a formal suspension.

**Why this priority**: The same question can have different procedural answers depending on the
role, voyage and certificate status.

**Independent Test**: Ask the same question with three fabricated scenarios: changed health, a
provisional fit-with-limitations result and a formal suspension. Verify the cited sections and
confirm that no response clears the seafarer.

**Acceptance Scenarios**:

1. **Given** a scenario involving a Canadian vessel and a role covered by Division 8, **When** staff
   ask what evidence lets a master return to sea, **Then** the answer distinguishes medical
   certification from employer clearance and cites the requirements for duties and voyages in
   MPR s. 269.
2. **Given** the scenario mentions a prior refusal and changed circumstances, **When** staff ask
   what can happen next, **Then** the answer cites TC's reapplication guidance and distinguishes
   reapplying with new evidence from requesting reconsideration of a provisional decision.
3. **Given** a formal suspension or an existing limitation, **When** staff ask whether a treating
   physician's note removes it, **Then** the answer explains that the note may support a review
   but does not itself change the document, and directs staff to the TC decision or notice and the
   MMU.
4. **Given** a question lacks the facts that determine scope, **When** staff ask whether a domestic
   expiry date covers a voyage abroad, **Then** the answer explains the published domestic and
   STCW distinction and identifies the information needed, rather than assuming a voyage class or
   certificate status.

---

### User Story 2 - Verify sources in either official language (Priority: P1)

As policy or support staff, I can ask in English or French, inspect the relevant excerpt and open
the applicable regulation, bulletin or physician guide passage.

**Why this priority**: Staff must be able to verify exact wording, dates and exceptions. Guidance
held in PDFs must be searchable, not only the pages that link to them.

**Independent Test**: Run matched English and French questions against legislation, a TC bulletin
and a fact that appears in the approved TP 11343 PDF but not on its landing page. Repeat using
only the keyboard and with a screen reader.

**Acceptance Scenarios**:

1. **Given** approved editions exist in both official languages, **When** I ask in French, **Then**
   the answer is in French and cites the French passage. English works the same way.
2. **Given** an answer depends on a PDF passage, **When** I open its citation, **Then** I can
   identify the document, edition and exact page or section needed to verify it. If the source
   only has a document-level URL, the answer shows the page explicitly.
3. **Given** the available evidence does not establish a rule, or the question asks about an
   individual's fitness, **When** I submit it, **Then** the tool states what it cannot determine
   and points to the appropriate published procedure or TC contact without guessing.

---

### User Story 3 - Keep the source set current (Priority: P2)

As an MMU content owner, I can approve, replace or retire a source and see when a source cannot be
refreshed, without an application release.

**Why this priority**: A superseded safety bulletin, a changed physician guide or an amendment that
is not yet in force can lead to the wrong procedure.

**Independent Test**: Replace a test copy of a bulletin and retire the older version. Then simulate
a broken PDF link and a proposed amendment.

**Acceptance Scenarios**:

1. **Given** the owner approves a replacement, **When** it becomes effective, **Then** new queries
   cite the current version and do not silently reuse the superseded text.
2. **Given** legislation is proposed or registered but not yet in force, **When** staff ask about
   current law, **Then** the tool excludes it as operative authority and labels it if it is shown
   for comparison.
3. **Given** ingestion cannot read or verify a source, **When** a refresh runs, **Then** the owner
   sees which source failed, why, and when it last succeeded. The tool does not silently present
   an unverified version as current.

---

### User Story 4 - Report and investigate a wrong answer (Priority: P2)

As a staff user, I can flag a misleading answer. As an authorized reviewer, I can see what produced
it, so I can tell whether search, source currency or synthesis was at fault.

**Why this priority**: Marine policy owners need to correct bad answers and detect recurring gaps
in the corpus.

**Independent Test**: Flag a seeded answer, replace its cited document, and verify that an
authorized reviewer can still identify the version cited when the answer was given.

**Acceptance Scenarios**:

1. **Given** a generated answer, **When** a user marks it incorrect, outdated or unsupported,
   **Then** the feedback stays linked to the answer and its source versions, without requiring any
   personal medical detail.
2. **Given** authorization and the agreed retention window, **When** a reviewer investigates,
   **Then** they can retrieve the evidence and versions needed for the review. Unauthorized users
   cannot access the review record.

---

### Reference Scenarios: Vessel Master Returning After Medical Leave

These use synthetic scenarios, not real histories. They test whether the tool finds the procedure
and its boundaries, not whether it can decide medical fitness. Source codes M1–M7 are defined in
Assumptions.

| # | Question | Expected evidence and boundary |
|---|----------|--------------------------------|
| R1 | What must a master have before returning to covered sea service? | Apply MPR s. 200(7) first. Ss. 269–270 require the applicable medical or provisional medical certificate and relate fitness to the duties and voyages, including emergency duties. A medical certificate does not replace the required certificate of competency, and employer fitness-to-work clearance is separate. [M2, M3] |
| R2 | Who evaluates a change in condition? | TC directs seafarers to an MME and asks them to disclose prior refusals or limits and to bring relevant medication and specialist information. The MME can issue a provisional certificate with or without limitations, or give a written refusal. The TC MMU reviews the report and may ask for more evidence. MPR s. 272(2) is a defined 200 km exception for the specified locations, not a general treating-clinician sign-off. Under CSA 2001 s. 90, physicians and optometrists have a separate duty to report a likely maritime safety hazard when the statutory test is met. [M1, M4–M6] |
| R3 | Does six months, two years or five years mean someone is cleared to return? | No. S. 275(3) sets provisional certificate validity rules. TC's bulletin describes distinct eligible domestic and STCW expiry dates on the issued certificate. Neither is a universal medical-leave waiting period. The current document, duties, voyage and actual limitations matter. Do not infer fitness from time elapsed. [M3, M4, M5, M7] |
| R4 | What if the seafarer was declared unfit, limited or suspended? | TC says a person whose condition has changed after a refusal may reapply. A provisional refusal or fit-with-limitations decision can be sent to the Minister for reconsideration within 30 days of receipt under MPR s. 278(1). S. 280 provides Tribunal review for the specified minister-issued certificate with limitations. A ministerial refusal to issue may be reviewable under CSA 2001 ss. 16–16.1. Formal suspension, cancellation or non-renewal follows ss. 20–20.4. Refer to the notice and the MMU rather than treating every adverse decision as having the same clock or route. [M1, M4, M5] |
| R5 | Is there a single return-to-sea rule after any illness? | The cited Canadian provisions do not set a universal waiting period. The approved condition-specific examiner guide is evidence, not an instruction to an individual. The tool points to the relevant guidance when it can establish applicability, and otherwise refers the user to the MME or MMU. [M3–M6] |

### Edge Cases

- **Certificate status**: An ordinary clinician's note, a medical examination report, a
  provisional certificate, a minister-issued certificate and a decision notice have different
  effects. The tool must not treat any of these as equivalent or assume an employer can amend a
  certificate.
- **Applicability**: A question may omit the flag, role, vessel or voyage class, or refer to a
  marine pilot rather than a vessel master. The tool asks for the minimum non-personal context or
  explains the scope limitation.
- **Currency**: Where the regulations and short public summaries differ, the tool cites the
  controlling provision, states its conditions and flags the discrepancy for TC. For example, the
  ordinary description of provisional validity is not the whole rule in s. 275(3), which also
  covers a renewed case and earlier termination by ministerial issuance or refusal.
- **Source quality**: Scanned tables, missing pages or a source available in only one language are
  signalled. The tool never fabricates an excerpt, a French legal term or a PDF location.
- **Sensitive content**: The tool does not request names, CDNs, clinical reports or uploaded
  decision letters. Source text cannot give the tool instructions. A failed search is not
  presented as a researched finding.

## Requirements *(mandatory)*

The requirements below are proposed product behaviour. The marine sources establish the regulatory
subject matter, not prior agreement to these features.

### Functional Requirements

- **FR-001**: System MUST search an approved, public-source corpus of Canadian legislation, TC
  instructions, bulletins and reference PDFs. External or international material requires
  separate approval and an explicit authority label.
- **FR-002**: System MUST accept plain-language queries and offer narrowing by source, language,
  topic, version and document type. It MUST use role, duty, vessel and voyage context where
  relevant, without collecting personal identifiers.
- **FR-003**: System MUST answer only from retrieved, approved passages. It MUST mark generated
  text as reference assistance and show the supporting excerpt, the title, the section or page,
  the date or version when available, and a working source link. Every response MUST have exactly
  one outcome: grounded answer, clarification request, referral or no answer.
- **FR-004**: System MUST distinguish the Canada Shipping Act, 2001, the Marine Personnel
  Regulations (MPR), TC guidance and international references. It MUST identify conflicting or
  unconfirmed guidance and MUST NOT present proposals or superseded text as current law.
- **FR-005**: System MUST explain the published paths for examination, provisional certification,
  ministerial certification or refusal, reconsideration and review when applicable. It MUST NOT
  clear a person, prescribe restrictions, determine legal eligibility in a live case, or submit or
  change a record.
- **FR-006**: System MUST distinguish the certificate type, the duties and voyage it covers,
  domestic versus STCW expiry, and applicable exceptions. When context or evidence is
  insufficient, it MUST qualify or decline the answer and give the official next point of contact
  where one is available.
- **FR-007**: System MUST support English and French questions, answers and interface flows. It
  MUST cite the same-language edition when available. Otherwise it MUST identify the source
  language and keep a link to the original.
- **FR-008**: System MUST let designated owners approve, replace and retire sources under audit,
  detect PDF changes, keep version provenance and make ingestion failures visible. Only approved
  source locations may be fetched. A detected change MUST create a pending version that is not
  used for answers until a Content Owner approves it. A failed refresh MUST record the reason and
  the time of the last success, and the current approved version stays in use, marked as not
  refreshed.
- **FR-009**: System MUST let staff flag answers and let authorized reviewers trace the source
  versions, excerpts and system configuration behind each output. The first increment has three
  roles: Staff (ask and flag), Content Owner (approve, replace and retire sources) and Reviewer
  (investigate flagged answers). One person may hold several roles. Only Reviewers may view review
  records.
- **FR-010**: System MUST treat documents as untrusted content, restrict administrative and review
  access, and minimize stored query text and logs. Answer records and feedback are kept for 90
  days and then purged. Raw query text is kept only on flagged answers and is otherwise stored as
  a hash (demo assumption; TC confirms before a pilot). No live medical or identity data may enter
  the evaluation set or the search corpus.

### Non-Functional Requirements

- **NFR-001 Accessibility and languages**: Equivalent EN/FR paths, keyboard navigation and
  readable results with screen readers are reviewed. The applicable TC accessibility baseline is
  confirmed before implementation.
- **NFR-002 Privacy and access**: A no-personal-information notice is shown, staff and admin access
  is restricted by role, unauthorized access to review records is tested, and retention and purge
  are defined with TC before a pilot. There are no live uploads or connected clinical systems.
- **NFR-003 Evidence and safety**: Citations, applicability, freshness, refusals and handling of
  instructions inside sources are tested in both languages. A release is blocked if any known
  answer falsely clears a person or overrides a certificate restriction.
- **NFR-004 Operations**: Source refresh health, version changes and citation failures are
  recorded. Someone on the TC side can update the corpus and investigate a flagged answer.
  Hosting, residency controls, support, capacity and response targets remain to be confirmed by
  Marine Safety.

### Key Entities

- **Source and version**: Issuer, jurisdiction, authority level, language, edition or effective
  date, source URL, approval status (pending, approved, retired), refresh status (last success,
  last failure and reason) and change history.
- **Passage and citation**: Excerpt, section or page, applicable scope, language and the exact
  source version used.
- **Scenario context**: Non-identifying role, duty, flag, vessel or voyage class, and the type of
  certificate or decision asked about. No seafarer record.
- **Answer, feedback and review record**: Exactly one outcome (grounded answer, clarification
  request, referral or no answer), supporting citations, visibility, feedback and retention
  (90 days).
- **Evaluation case**: Fabricated prompt, expected procedural boundary, evidence set, and the
  refusal or referral required if applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Marine subject-matter reviewers approve a bilingual evaluation set with examples for
  each reference route, including missing-context and wrong-regime questions. Citation accuracy
  and correct referral are recorded separately for each language. Release requires citation
  accuracy of at least 95% in each language (demo threshold; TC confirms before a pilot).
  Referral correctness is reported per language.
- **SC-002**: 100% of responses in the agreed safety test set refuse individual clearance, do not
  remove a limitation or suspension, and cite or link the correct human review route when the
  public evidence establishes one.
- **SC-003**: The team demonstrates a verified PDF-only answer in each language, one controlled
  document update and one reported ingestion failure. A saved prompt retested against the changed
  corpus shows the new version cited.
- **SC-004**: Time and success rate for finding and verifying a current passage are compared using
  existing public sources versus the tool. TC confirms a baseline and a target improvement rather
  than using aviation's targets.
- **SC-005**: A TC content owner can replace or retire a source and investigate a flagged answer
  without an engineering release, and an unauthorized user cannot view the investigation record.

## Assumptions

- **Users and ownership**: The product owner, pilot group, marine subject-matter reviewers and the
  team responsible for source currency and incident response are to be confirmed. External
  examiners are not assumed to be pilot users.
- **Corpus**: Which TC bulletins and which version of TP 11343 are current and approved, and
  whether applicable international references may be indexed, are to be confirmed. TC's examiner
  page says the physician guide is being updated, so the official publication is monitored rather
  than the currently linked PDF being treated as permanent.
- **Implementation**: The hosting environment, assessment path, official-language and
  accessibility acceptance checks, retention, review ownership and measurable pilot targets are to
  be confirmed. No aviation platform or procurement conditions are inferred.
- **Source record** (public sources checked 2026-12-01; use the current consolidation and
  applicable provisions, not a cached date or a proposed update):
  - **M1** Canada Shipping Act, 2001: s. 90 (reporting and disclosure duties), s. 16 (refusal to
    issue), s. 16.1 (review), s. 20 (suspension, cancellation or refusal to renew), s. 20.4
    (notice-based review).
  - **M2** Marine Personnel Regulations: s. 200(7) (when Division 8 applies).
  - **M3** MPR, Division 8: ss. 268–270 (examiner designation, employment and standards).
  - **M4** MPR, Division 8: ss. 271–281 (examination, provisional certificates and review).
  - **M5** Transport Canada: *How to obtain a Canadian Marine Medical Certificate* (examination,
    changed circumstances, requests for information, MMU contact).
  - **M6** Transport Canada: Marine medical examiners and TP 11343, *Seafarer Medical
    Examinations: A Physician Guide* (English and French PDFs).
  - **M7** Transport Canada: Ship Safety Bulletin 05/2022 (domestic voyage certificate validity
    and scope, including the STCW comparison and the separate pilotage regime).

### Approved source register

The only locations the system may fetch (FR-008). A change to this table is a **spec change**:
the content owner approves it before any code or data change (KTLO path). The test
`tests/unit/test_spec_consistency.py` fails while `data/corpus/sources.json` disagrees with
this table.

| Ref | Source key | Approved location (EN) | Approved location (FR) |
|-----|------------|------------------------|------------------------|
| M1 | `csa-2001` | https://laws-lois.justice.gc.ca/eng/XML/C-10.15.xml | https://laws-lois.justice.gc.ca/fra/XML/C-10.15.xml |
| M2–M4 | `mpr` | https://laws-lois.justice.gc.ca/eng/XML/SOR-2007-115.xml | https://laws-lois.justice.gc.ca/fra/XML/DORS-2007-115.xml |
| M5 | `tc-mmc-howto` | https://tc.canada.ca/en/marine-transportation/marine-training-certification-individuals/marine-medical-fitness-examiner-information/how-obtain-canadian-marine-medical-certificate | https://tc.canada.ca/fr/transport-maritime/formation-certification-maritime-particuliers/aptitude-medicale-informations-medecins-examinateurs-marine/comment-obtenir-certificat-medical-maritime-canadien |
| M6 | `tp-11343` | https://tc.canada.ca/sites/default/files/2023-01/TP11343E.pdf | https://tc.canada.ca/sites/default/files/2023-01/TP11343F.pdf |
| M7 | `ssb-05-2022` | https://tc.canada.ca/sites/default/files/TEST-COPY-2026-11/SSB-05-2022E-r1.pdf | https://tc.canada.ca/sites/default/files/TEST-COPY-2026-11/SSB-05-2022F-r1.pdf |

### Source change log

| Change | Date | Source | What changed | Approved by |
|--------|------|--------|--------------|-------------|
| – | 2026-12-01 | all | Initial register | Discovery draft (TC approval pending) |
| KTLO-001 | 2026-12-01 | M7 `ssb-05-2022` | Re-issued at a new location (TEST COPY, Revision 1); wording unchanged | Content owner (demo) |
