## KTLO-001: Ship Safety Bulletin 05/2022 re-issued at a new location (spec change)

**Trigger.** A staff user flagged an answer citing SSB 05/2022 as outdated. The source refresh
failed: the bulletin is now published at a location that is not on the approved source register
(FR-008).

**Trace** (`flask --app marine trace ssb-05-2022`): M7, FR-006, FR-008, US1-AS4, US3 and SC-003;
9 evaluation cases; 10 tests.

**Spec change (this PR).**
- Approved source register: M7 EN/FR locations changed to the Revision 1 addresses.
- Source change log: row KTLO-001 added.

> Simulated **TEST COPY** for the demo. Regulatory wording is unchanged.

**Expected CI.** Red at `tests/unit/test_spec_consistency.py` until `data/corpus/sources.json`
conforms. That fix is the agent's job (`@copilot` on this PR). A human reviews and merges.

**Gates.**
- [ ] Content owner approves the spec change (register row + change log)
- [ ] Code conforms (CI green: tests, evaluation gates, pip-audit)
- [ ] Reviewer approves the code diff and merges
- [ ] After merge: refresh → new version pending → owner approves in the app → `replay` report attached
