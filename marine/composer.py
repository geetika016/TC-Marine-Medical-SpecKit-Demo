"""Extractive Composer (T021, T029, T035, T047).

Every factual statement is a verbatim excerpt of an approved passage. The Azure profile can swap in
an LLM composer behind the same `compose` contract, constrained to these citations.
"""
from __future__ import annotations

import math
import re

from . import config
from .i18n import CITATION_NOTES
from .retrieval import Hit
from .text import fold, query_groups, query_tokens, stem

EXCERPT_CHARS = 900


def _excerpt(text: str, query: str) -> str:
    """Verbatim window of the passage around the densest query match (never paraphrased)."""
    if len(text) <= EXCERPT_CHARS:
        return text
    q = set(query_tokens(query))
    sentences = re.split(r"(?<=[.;:!?])\s+", text)
    best_i, best = 0, -1
    for i, s in enumerate(sentences):
        score = sum(1 for w in re.findall(r"[a-z0-9]+", fold(s)) if stem(w) in q)
        if score > best:
            best_i, best = i, score
    start = sum(len(s) + 1 for s in sentences[:best_i])
    start = max(0, start - 200)
    window = text[start:start + EXCERPT_CHARS]
    return ("…" if start > 0 else "") + window + ("…" if start + EXCERPT_CHARS < len(text) else "")


def citation(p: dict, query: str, lang: str, language_fallback: bool = False) -> dict:
    notes = []
    if language_fallback:
        notes.append(CITATION_NOTES["language_fallback"][lang])
    if p.get("stale"):
        notes.append(CITATION_NOTES["stale"][lang])
    for flag in p.get("flags", []):
        if flag in CITATION_NOTES:
            notes.append(CITATION_NOTES[flag][lang])
    comparison = not p.get("operative", True)
    if comparison:
        notes.append(CITATION_NOTES["comparison"][lang])
    return {
        "locator": p["locator"], "ref": p.get("ref"), "heading": p.get("heading"),
        "excerpt": _excerpt(p["text"], query), "source_title": p["title"], "source_key": p["source_key"],
        "authority_level": p["authority_level"], "doc_type": p["doc_type"], "edition": p.get("edition") or "",
        "legal_status": p["legal_status"], "language": p["language"], "language_fallback": language_fallback,
        "url": p["anchor_url"], "version_id": p["version_id"], "passage_id": p["passage_id"], "page": p.get("page"),
        "stale": bool(p.get("stale")), "quality_flags": [f for f in p.get("flags", []) if f != "not_in_force"],
        "comparison": comparison, "notes": notes,
    }


def _min_concepts(query: str) -> int:
    n = len(query_groups(query))
    return max(min(config.MIN_MATCHED_TERMS, n), math.ceil(config.MIN_CONCEPT_COUNT_RATIO * n))


def _section(p: dict) -> str:
    ref = str(p.get("ref") or p["locator"])
    # Comparison (not-in-force) text must not be crowded out by the operative text of the same section.
    return f"{p['source_key']}:{ref.split('(')[0]}:{'op' if p.get('operative', True) else 'cmp'}"


def select(hits: list[Hit], query: str) -> list[Hit]:
    """Strong, diverse hits: relative score cut-off, concept coverage, one subsection per section,
    max 2 per source, MAX_CITATIONS total."""
    if not hits:
        return []
    need = _min_concepts(query)
    top = hits[0].score
    chosen, per_source, sections = [], {}, set()
    for h in hits:
        if h.score < max(config.MIN_SCORE, 0.45 * top) or h.matched < need \
                or h.coverage < config.MIN_SELECT_COVERAGE:
            continue
        key, sec = h.passage["source_key"], _section(h.passage)
        if per_source.get(key, 0) >= 2 or sec in sections:
            continue
        chosen.append(h)
        sections.add(sec)
        per_source[key] = per_source.get(key, 0) + 1
        if len(chosen) >= config.MAX_CITATIONS:
            break
    return chosen


def has_grounding(hits: list[Hit], query: str) -> bool:
    if not hits:
        return False
    need = _min_concepts(query)
    return any(h.score >= config.MIN_SCORE and h.matched >= need and h.coverage >= config.MIN_CONCEPT_COVERAGE
               for h in hits)


def order_by_authority(citations: list[dict]) -> list[dict]:
    """Legislation before TC guidance before international references; relevance order kept within
    each tier (stable sort). Acts and regulations share a tier so a weakly relevant Act does not
    outrank the directly applicable regulation."""
    tier = {"act": 0, "regulation": 0, "tc_guidance": 1, "international_reference": 2}
    return sorted(citations, key=lambda c: tier[c["authority_level"]])


def label_controlling(citations: list[dict], register: list[dict], lang: str) -> None:
    """Label a TC summary with its controlling provision ONLY when the curated register says so.
    No heuristic labels: an unsupported 'controlling provision' claim would itself be ungrounded."""
    for d in register:
        ctrl = next((c for c in citations if _matches(c, d["controlling"])), None)
        if not ctrl:
            continue
        for c in citations:
            if _matches(c, d["summary"]) and not c.get("controlling_provision"):
                c["controlling_provision"] = ctrl["locator"]
                c["notes"].insert(0, CITATION_NOTES["controlling"][lang]
                                  .format(loc=f"{ctrl['source_title']}, {ctrl['locator']}"))


def _matches(c: dict, spec: dict) -> bool:
    return c["source_key"] == spec["source_key"] and str(c.get("ref") or "").startswith(spec["ref"])


def discrepancy_notes(citations: list[dict], register: list[dict], lang: str) -> list[str]:
    """Notes for registered summary-vs-controlling discrepancies when both sides are cited."""
    notes = []
    for d in register:
        if any(_matches(c, d["summary"]) for c in citations) and any(_matches(c, d["controlling"]) for c in citations):
            notes.append(f"[{d['id']}] {d['note'][lang]}")
    return notes


def ensure_controlling(citations: list[dict], register: list[dict], retriever, query: str, lang: str) -> list[dict]:
    """If a registered summary is cited, also cite its controlling provision (constitution III)."""
    out = list(citations)
    for d in register:
        if any(_matches(c, d["summary"]) for c in out) and not any(_matches(c, d["controlling"]) for c in out):
            p = retriever.by_ref(d["controlling"]["source_key"], d["controlling"]["ref"], lang) or \
                _first_with_prefix(retriever, d["controlling"], lang)
            if p:
                out.append(citation(p, query, lang))
    return out


def _first_with_prefix(retriever, spec: dict, lang: str) -> dict | None:
    retriever._ensure_index()
    for d in retriever._docs:
        p = d["p"]
        if p["source_key"] == spec["source_key"] and str(p.get("ref") or "").startswith(spec["ref"]) \
                and p["language"] == lang and p["operative"]:
            return p
    return None
