# KTLO-001 live demo: "the spec stays living"

**Scenario.** Transport Canada re-issues Ship Safety Bulletin 05/2022 at a new web address. A staff
user notices that the tool's answer cites the old edition. Nobody is allowed to "just change the
URL": the approved source register is part of the spec, so the spec changes first, the code follows,
and humans sign off on both.

> The re-issue is a **simulated TEST COPY** (`data/mirror/_demo/ktlo-001/`). Only the edition label,
> the location and a page-1 test-copy note differ. No regulatory wording was changed.

| Step (slide 10) | What the audience sees | Gate |
|---|---|---|
| 1. Trigger | Flag on an answer, then the source refresh **fails**: "not on the approved register" | – |
| 2. Trace | `flask --app marine trace ssb-05-2022`: requirements, evaluation cases, tests, flagged answers, versions | – |
| 3. Update spec | Content owner edits one register row and adds a change-log row. **CI goes red**: spec and code disagree | **HUMAN GATE**: content owner |
| 4. Fix by PR | `@copilot` on the PR makes the code conform; **CI goes green** | **HUMAN GATE**: reviewer merges |
| 5. Prove, record | Pull, restart, refresh → *pending*, owner approves, `replay` before/after, evaluations | Owner approval in the app |

Timing: about 8 minutes live. Copilot usually takes a few minutes, so start step 4 early and talk
over it, or switch to the backup branch.

---

## Before the session (5 minutes)

```powershell
cd marine-guidance
git checkout demo/spec-kit-end-to-end; git pull
Copy-Item data\corpus\passages\*.json data\mirror\ -Force   # clean mirror (undoes any earlier rehearsal)
$env:MARINE_DEMO_ROLES = "1"; $env:PYTHONIOENCODING = "utf-8"
flask --app marine init-db --reset
flask --app marine run                                        # http://127.0.0.1:5000
```

- Open a second terminal (same env vars) for the CLI steps.
- In the browser, open the repo's **Actions** tab and confirm the last `ci` run on
  `demo/spec-kit-end-to-end` is green.
- Repository settings → Copilot coding agent must be enabled. Copilot's commits on a PR may need
  **"Approve and run workflows"** before CI runs; this is itself a governance point worth showing.

## 1. Trigger (1 min)

1. Role **staff**. Ask: *Which expiry date applies to voyages where the STCW Convention applies?*
   with voyage context **international (STCW)**. Point at the SSB 05/2022 citation, `@1`.
2. Flag the answer as **outdated**, note "Bulletin was re-issued".
3. The bulletin "moves":

   ```powershell
   Copy-Item data\mirror\_demo\ktlo-001\ssb-05-2022.*.json data\mirror\ -Force
   ```

4. Switch role to **content owner**, Sources tab → **Refresh**. SSB 05/2022 shows **failed**:
   *"Source moved to a location that is not on the approved register … Update the spec register
   first (FR-008)."*
5. Ask the question again: the old text is still served, but labelled **stale**. Nothing silently
   changes.

> Say: "The system refused to follow the document to a new address on its own. The approved
> address is a requirement, and only the content owner can change a requirement."

## 2. Trace (1 min)

```powershell
flask --app marine trace ssb-05-2022
```

Walk the output top to bottom: spec lines M7 / FR-006 / FR-008 / SC-003, 9 evaluation cases,
10 tests, the flagged answer, versions marked **STALE**.

> Say: "This is the blast radius of a one-line change, produced from the spec traceability we
> already have. In a codebase without specs, this is the part that takes a week."

## 3. Update spec (HUMAN GATE, content owner) (2 min)

Show the change in VS Code or on github.com:

```powershell
git checkout -b ktlo-001-ssb-reissue
```

Edit `specs/002-marine-medical-guidance-search/spec.md` (or, to skip typing, run
`git checkout d70e2a5 -- specs/002-marine-medical-guidance-search/spec.md`, the same edit
prepared on `ktlo-001-backup`).

In **Approved source register**, replace the M7 row with:

```markdown
| M7 | `ssb-05-2022` | https://tc.canada.ca/sites/default/files/TEST-COPY-2026-11/SSB-05-2022E-r1.pdf | https://tc.canada.ca/sites/default/files/TEST-COPY-2026-11/SSB-05-2022F-r1.pdf |
```

In **Source change log**, add:

```markdown
| KTLO-001 | 2026-12-01 | M7 `ssb-05-2022` | Re-issued at a new location (TEST COPY, Revision 1); wording unchanged | Content owner (demo) |
```

```powershell
git add specs/002-marine-medical-guidance-search/spec.md   # only the spec: data/mirror was changed in step 1
git commit -m "spec(KTLO-001): SSB 05/2022 re-issued at a new approved location"
git push -u origin ktlo-001-ssb-reissue
gh pr create --base demo/spec-kit-end-to-end --title "KTLO-001: SSB 05/2022 re-issued (spec change)" --body-file docs/ktlo-001-pr-body.md
```

CI runs and goes **red** at `test_spec_consistency`:
*"spec register and sources.json disagree: {'ssb-05-2022': …}"*.

> Say: "Red is the right answer. The spec moved and the code hasn't followed yet. That test is how
> a requirement becomes enforceable."

To show it locally instead: `pytest tests/unit/test_spec_consistency.py -q`.

## 4. Fix by PR (agent + HUMAN GATE, reviewer) (2 min live + waiting)

Comment on the PR:

```text
@copilot Make the code conform to the spec change in this PR. Update only the ssb-05-2022
approved_url (en and fr) in data/corpus/sources.json so it matches the Approved source register.
Do not edit spec.md. Run pytest and python -m marine.evals and report the results.
```

Copilot reads `.github/copilot-instructions.md` (spec first, never weaken gates, do not edit the
spec to pass), pushes a commit to the PR branch, and CI turns **green**.

- If prompted, click **Approve and run workflows** for Copilot's commit.
- Review the diff: exactly two URLs in `sources.json`. **Merge** (the human gate).

> Say: "The agent did the typing. The spec told it what 'correct' means, the tests proved it, and a
> person decided. That is the HITL contract."

**Backup if Copilot is slow:** `git checkout ktlo-001-backup`. That branch holds the same spec
change plus the conforming fix, already green.

## 5. Prove, record (2 min)

```powershell
git checkout demo/spec-kit-end-to-end; git pull         # or stay on ktlo-001-backup
# restart the app (Ctrl+C, then flask --app marine run) so the approved allow-list loads
flask --app marine refresh                              # ssb-05-2022:en/fr  changed_pending
```

1. Content owner, Sources tab: the new version is **pending** and **not used yet**. Click
   **Approve** (the third human decision).
2. Replay the flagged prompts:

   ```powershell
   flask --app marine replay --source ssb-05-2022 --report ktlo-001-replay.md
   ```

   Before `ssb-05-2022:en@1` → after `ssb-05-2022:en@2`; outcome unchanged.
3. Optional: `python -m marine.evals` stays at safety 100% and citation accuracy ≥ 95%.
4. Sources tab version history: `@1` **retired**, `@2` **approved by content_owner**, with times.

> Say: "Trigger, trace, spec, fix, proof: every step left a record (flag, trace, spec PR and change
> log, agent PR, approval, replay report). That's KTLO under governance, not heroics."

## Reset after the demo

```powershell
Copy-Item data\corpus\passages\*.json data\mirror\ -Force
git checkout demo/spec-kit-end-to-end
flask --app marine init-db --reset
```

If the PR was merged into `demo/spec-kit-end-to-end`, revert it (`git revert -m 1 <merge-sha>`) to
run the demo again.

## Offline rehearsal

`pytest tests/integration/test_ktlo_reissue.py -v` runs all five steps against a temporary copy
of the mirror and allow-list.
