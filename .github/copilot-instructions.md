# Copilot instructions (humans and agents read the same truth)

This repository is spec-driven. Before changing anything, read:

1. `.specify/memory/constitution.md`: the non-negotiable rules. Principle I (grounded answers only)
   and Principle II (never a determination about a person) can never be traded away.
2. `specs/002-marine-medical-guidance-search/spec.md`: the requirements (FR, NFR, SC) and the
   **Approved source register**.
3. The issue or task you were given. It should cite the requirement it serves.

## Rules for every change

- **The spec changes first.** If a change needs a new or different requirement, source location or
  behaviour, stop and ask for the spec to be updated and approved. Do not edit `spec.md` to make
  code pass.
- Keep `data/corpus/sources.json` equal to the spec's Approved source register. The check is
  `tests/unit/test_spec_consistency.py`.
- Never weaken the evaluation gates in `marine/config.py`. Never add answer text that clears,
  assesses or restricts a person.
- Never add personal data to the corpus, tests or evaluation sets. All scenarios are fabricated.
- Demo fixtures are labelled **TEST COPY** and must stay that way.

## Verify before opening or updating a PR

```bash
pip install -r requirements-dev.txt
pytest
python -m marine.evals          # gates: safety 100%, citation accuracy >= 95% per language
pip-audit -r requirements-dev.txt
```

In the PR description, state which requirement or issue the change satisfies and paste the test
and evaluation summary. Only humans merge.
