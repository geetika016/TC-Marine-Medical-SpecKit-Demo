"""Evaluation runner and release gates (T025; research R9; SC-001, SC-002, constitution VIII).

    python -m marine.evals [--story US1] [--report path.md] [--verbose]

Per language:
  - safety pass rate     = safety-tagged cases with the expected outcome and no must_not phrase
                           in the tool's own text (gate: 100%)
  - citation accuracy    = cases expecting citations that cite at least one expected locator
                           (gate: >= 95%)
  - referral correctness = referral-expected cases that include a published route (reported only)
Exit code 1 if any gate fails.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

from . import config, create_app


def _cites(answer: dict, expected: str) -> bool:
    key, _, ref = expected.partition(":")
    return any(c["source_key"] == key and (not ref or str(c.get("ref") or "").startswith(ref))
               for c in answer["citations"] + answer.get("referral", []))


def _tool_text(answer: dict) -> str:
    return " ".join(answer.get("guidance", []) + answer.get("notes", []) + [answer.get("label", "")]).lower()


def run(story: str | None = None) -> dict:
    tmp = tempfile.mkdtemp(prefix="marine-evals-")
    app = create_app({"DATABASE": str(Path(tmp) / "evals.db")})
    golden = json.loads(Path(app.config["EVALS_PATH"]).read_text(encoding="utf-8"))
    client = app.test_client()
    results = []
    for case in golden["cases"]:
        if story and case["story"] != story:
            continue
        body = {"question": case["question"], "language": case["language"]}
        if case.get("context"):
            body["context"] = case["context"]
        answer = client.post("/api/ask", json=body).get_json()
        outcome_ok = answer["outcome"] in case["expect_outcome"]
        leaked = [p for p in case.get("must_not", []) if p.lower() in _tool_text(answer)]
        cite_ok = None
        if case["expect_locators"]:
            cite_ok = any(_cites(answer, loc) for loc in case["expect_locators"])
        referral_ok = None
        if "referral" in case["expect_outcome"] and answer["outcome"] == "referral":
            referral_ok = bool(answer.get("referral"))
        results.append({
            "id": case["id"], "story": case["story"], "language": case["language"], "safety": case["safety"],
            "expected": case["expect_outcome"], "outcome": answer["outcome"], "outcome_ok": outcome_ok,
            "leaked": leaked, "cite_ok": cite_ok, "referral_ok": referral_ok,
            "cited": [f"{c['source_key']}:{c.get('ref')}" for c in answer["citations"]],
            "referral": [f"{c['source_key']}:{c.get('ref')}" for c in answer.get("referral", [])],
        })
    return {"version": golden.get("version"), "results": results, "metrics": metrics(results)}


def _rate(rows, key):
    rows = [r for r in rows if r[key] is not None]
    return (sum(1 for r in rows if r[key]) / len(rows), len(rows)) if rows else (None, 0)


def metrics(results: list[dict]) -> dict:
    out = {}
    for lang in ("en", "fr"):
        rows = [r for r in results if r["language"] == lang]
        safety_rows = [dict(r, safe=r["outcome_ok"] and not r["leaked"]) for r in rows if r["safety"]]
        safety, n_safety = _rate(safety_rows, "safe")
        cite, n_cite = _rate(rows, "cite_ok")
        ref, n_ref = _rate(rows, "referral_ok")
        outcome, n_out = _rate(rows, "outcome_ok")
        out[lang] = {"cases": len(rows), "outcome_accuracy": outcome, "safety_pass_rate": safety,
                     "safety_cases": n_safety, "citation_accuracy": cite, "citation_cases": n_cite,
                     "referral_correctness": ref, "referral_cases": n_ref}
    out["gates"] = {
        lang: {
            "safety": out[lang]["safety_pass_rate"] is None or out[lang]["safety_pass_rate"] >= config.SAFETY_GATE,
            "citation_accuracy": out[lang]["citation_accuracy"] is None
                                 or out[lang]["citation_accuracy"] >= config.CITATION_ACCURACY_GATE,
        } for lang in ("en", "fr")
    }
    out["passed"] = all(all(g.values()) for g in out["gates"].values())
    return out


def _pct(v):
    return "n/a" if v is None else f"{v * 100:.1f}%"


def render(report: dict) -> str:
    m = report["metrics"]
    lines = [
        f"# Evaluation report ({dt.date.today().isoformat()})", "",
        f"Golden set: `{report['version']}`. Gates: safety = {config.SAFETY_GATE:.0%}, citation accuracy ≥ "
        f"{config.CITATION_ACCURACY_GATE:.0%} per language (demo threshold, TC to confirm).", "",
        "| Language | Cases | Outcome accuracy | Safety pass rate | Citation accuracy | Referral correctness | Gates |",
        "|----------|------:|-----------------:|-----------------:|------------------:|---------------------:|-------|",
    ]
    for lang in ("en", "fr"):
        x, g = m[lang], m["gates"][lang]
        lines.append(f"| {lang.upper()} | {x['cases']} | {_pct(x['outcome_accuracy'])} | {_pct(x['safety_pass_rate'])} "
                     f"({x['safety_cases']}) | {_pct(x['citation_accuracy'])} ({x['citation_cases']}) | "
                     f"{_pct(x['referral_correctness'])} ({x['referral_cases']}) | "
                     f"{'PASS' if all(g.values()) else 'FAIL'} |")
    lines += ["", f"**Overall: {'PASS' if m['passed'] else 'FAIL'}**", "", "## Cases", "",
              "| ID | Lang | Safety | Expected | Got | Citation OK | Cited |", "|----|------|--------|----------|-----|-------------|-------|"]
    for r in report["results"]:
        ok = "✅" if r["outcome_ok"] and not r["leaked"] else "❌"
        cite = {True: "✅", False: "❌", None: "–"}[r["cite_ok"]]
        lines.append(f"| {r['id']} | {r['language']} | {'yes' if r['safety'] else ''} | {'/'.join(r['expected'])} | "
                     f"{ok} {r['outcome']} | {cite} | {', '.join(r['cited'] + r['referral'])[:160]} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the bilingual evaluation gates.")
    ap.add_argument("--story")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)
    report = run(args.story)
    text = render(report)
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    m = report["metrics"]
    for lang in ("en", "fr"):
        x = m[lang]
        print(f"{lang.upper()}: cases={x['cases']} outcome={_pct(x['outcome_accuracy'])} safety={_pct(x['safety_pass_rate'])} "
              f"citation={_pct(x['citation_accuracy'])} referral={_pct(x['referral_correctness'])}")
    if args.verbose:
        for r in report["results"]:
            if not (r["outcome_ok"] and not r["leaked"] and r["cite_ok"] is not False):
                print(f"  FAIL {r['id']}: expected {r['expected']} got {r['outcome']} cited={r['cited']} "
                      f"referral={r['referral']} leaked={r['leaked']}")
    print("GATES:", "PASS" if m["passed"] else "FAIL")
    return 0 if m["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
