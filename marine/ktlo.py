"""KTLO tooling: trace a source to everything it touches, and replay saved prompts (constitution VII).

    flask --app marine trace ssb-05-2022            # Trace step: requirements, evaluation cases, tests, answers, versions
    flask --app marine replay --source ssb-05-2022  # Prove step: re-run saved prompts, compare cited versions
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import config
from .domain import ScenarioContext

SPEC_PATH = config.ROOT / "specs" / "002-marine-medical-guidance-search" / "spec.md"
TESTS_DIR = config.ROOT / "tests"


def _spec_hits(refs: list[str], spec_path: Path = SPEC_PATH) -> list[dict]:
    """Lines in spec.md that define or mention each traced requirement id."""
    lines = spec_path.read_text(encoding="utf-8").splitlines()
    patterns = {}
    for ref in refs:
        if re.fullmatch(r"US\d-AS\d", ref):  # acceptance scenario -> the user story heading
            patterns[ref] = re.compile(rf"### User Story {ref[2]}\b")
        elif re.fullmatch(r"US\d", ref):
            patterns[ref] = re.compile(rf"### User Story {ref[2]}\b")
        elif re.fullmatch(r"M\d", ref):
            patterns[ref] = re.compile(rf"\*\*{ref}\*\*")
        else:
            patterns[ref] = re.compile(rf"\*\*{re.escape(ref)}\*\*")
    hits = []
    for ref, rx in patterns.items():
        for i, line in enumerate(lines, 1):
            if rx.search(line):
                hits.append({"ref": ref, "line": i, "text": line.strip()[:140]})
                break
    return hits


def _tests_touching(source_key: str, tests_dir: Path = TESTS_DIR) -> list[dict]:
    found = []
    for path in sorted(tests_dir.rglob("test_*.py")):
        current, names = None, []
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*def (test_\w+)", line)
            if m:
                current = m.group(1)
            elif current and source_key in line and current not in names:
                names.append(current)
        if names:
            found.append({"file": str(path.relative_to(config.ROOT)).replace("\\", "/"), "tests": names})
    return found


def trace(source_key: str, registry, store, evals_path: Path = config.EVALS_PATH) -> dict:
    sources = json.loads(Path(registry.sources_path).read_text(encoding="utf-8"))["sources"]
    src = next((s for s in sources if s["source_key"] == source_key), None)
    if src is None:
        raise KeyError(f"Unknown source key: {source_key}")
    cases = json.loads(Path(evals_path).read_text(encoding="utf-8"))["cases"]
    golden = [c["id"] for c in cases if any(l.split(":")[0] == source_key for l in c["expect_locators"])]
    units = [u for u in registry.units() if u["source_key"] == source_key]
    with store.connect() as conn:
        rows = conn.execute(
            "SELECT a.answer_id, a.created_at, a.outcome, a.citations, GROUP_CONCAT(DISTINCT f.kind) AS kinds "
            "FROM answers a LEFT JOIN feedback f ON f.answer_id = a.answer_id GROUP BY a.answer_id").fetchall()
    answers = []
    for r in rows:
        cited = sorted({c["version_id"] for c in json.loads(r["citations"]) if c.get("source_key") == source_key})
        if cited:
            answers.append({"answer_id": r["answer_id"], "flagged": r["kinds"], "cited_versions": cited})
    return {
        "source_key": source_key,
        "ref": src.get("ref"),
        "title": src["title"],
        "approved_url": src["approved_url"],
        "spec": _spec_hits(src.get("spec_refs", [])),
        "golden_cases": golden,
        "tests": _tests_touching(source_key),
        "answers": answers,
        "units": [{"unit_id": u["unit_id"], "current": (u["current_version"] or {}).get("version_id"),
                   "pending": [v["version_id"] for v in u["pending_versions"]], "stale": u["stale"],
                   "last_failure_reason": u["last_failure_reason"]} for u in units],
    }


def render_trace(t: dict) -> str:
    out = [f"TRACE {t['source_key']} ({t['ref']}) – {t['title']['en']}", ""]
    out.append("Spec requirements it touches:")
    out += [f"  {h['ref']:<8} spec.md:{h['line']:<4} {h['text']}" for h in t["spec"]] or ["  (none)"]
    out.append(f"\nEvaluation cases ({len(t['golden_cases'])}): " + ", ".join(t["golden_cases"]))
    out.append(f"\nTests ({sum(len(f['tests']) for f in t['tests'])}):")
    out += [f"  {f['file']}: {', '.join(f['tests'])}" for f in t["tests"]] or ["  (none)"]
    flagged = [a for a in t["answers"] if a["flagged"]]
    out.append(f"\nStored answers citing it: {len(t['answers'])} (flagged: {len(flagged)})")
    out += [f"  {a['answer_id'][:8]} flagged={a['flagged']} cited={', '.join(a['cited_versions'])}" for a in flagged]
    out.append("\nVersions:")
    for u in t["units"]:
        status = f"STALE – {u['last_failure_reason']}" if u["stale"] else "ok"
        out.append(f"  {u['unit_id']:<18} current={u['current']} pending={u['pending'] or '-'} refresh={status}")
    return "\n".join(out)


def replay(agent, store, source_key: str | None = None) -> list[dict]:
    """Re-run saved (flagged) prompts and compare cited versions before and after (SC-003)."""
    results = []
    for f in store.flagged_answers():
        rec = store.get_answer(f["answer_id"])
        if not rec or not rec.get("query_text"):
            continue
        before = sorted({c["version_id"] for c in rec["citations"]})
        if source_key and not any(v.startswith(f"{source_key}:") for v in before):
            continue
        new = agent.answer(rec["query_text"], rec["language"], ScenarioContext.from_dict(rec["context"]))
        after = sorted({c["version_id"] for c in new["citations"] + new.get("referral", [])})
        results.append({
            "answer_id": rec["answer_id"], "question": rec["query_text"], "outcome_before": rec["outcome"],
            "outcome_after": new["outcome"], "versions_before": before, "versions_after": after,
            "changed": before != after, "replay_answer_id": new["answer_id"],
        })
    return results


def render_replay(rows: list[dict]) -> str:
    if not rows:
        return "No saved prompts to replay (flag an answer with its question text first)."
    out = ["| Saved prompt | Outcome before → after | Cited versions before | Cited versions after |",
           "|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['question'][:60]} | {r['outcome_before']} → {r['outcome_after']} | "
                   f"{', '.join(r['versions_before'])} | {', '.join(r['versions_after'])} |")
    return "\n".join(out)
