"""Retriever interface + in-process BM25 implementation (T011, T028, T035; research R3).

The Azure profile would implement the same `Retriever.search` contract with Foundry IQ.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Protocol

from .text import query_groups, tokens


@dataclass
class Hit:
    passage: dict
    score: float
    matched: int
    language_fallback: bool = False
    coverage: float = 0.0


# Mild prior so controlling provisions outrank summaries on near-ties (constitution III).
AUTHORITY_PRIOR = {"act": 1.2, "regulation": 1.2, "tc_guidance": 1.05, "international_reference": 1.0}
DOC_TYPE_PRIOR = {"physician_guide": 0.95}


@dataclass
class SearchFilters:
    language: str = "en"
    source_keys: list[str] = field(default_factory=list)
    doc_types: list[str] = field(default_factory=list)
    include_not_in_force: bool = False


class Retriever(Protocol):
    def search(self, query: str, filters: SearchFilters, k: int = 8) -> list[Hit]: ...


class BM25Retriever:
    def __init__(self, registry, k1: float = 1.5, b: float = 0.75):
        self.registry = registry
        self.k1, self.b = k1, b
        self._built_revision = -1
        self._docs: list[dict] = []

    def _ensure_index(self) -> None:
        if self._built_revision == self.registry.revision:
            return
        self._docs = []
        for p in self.registry.passages(include_comparison=True):
            body = " ".join(filter(None, [p["title"], p.get("heading"), p["locator"], p["text"]]))
            tf = Counter(tokens(body))
            self._docs.append({"p": p, "tf": tf, "len": sum(tf.values())})
        self._df: dict[str, Counter] = {}
        self._avgdl: dict[str, float] = {}
        self._n: dict[str, int] = {}
        for lang in ("en", "fr"):
            docs = [d for d in self._docs if d["p"]["language"] == lang]
            df: Counter = Counter()
            for d in docs:
                df.update(d["tf"].keys())
            self._df[lang] = df
            self._n[lang] = max(len(docs), 1)
            self._avgdl[lang] = (sum(d["len"] for d in docs) / len(docs)) if docs else 1.0
        self._built_revision = self.registry.revision

    def _idf(self, t: str, lang: str) -> float:
        df, n = self._df[lang], self._n[lang]
        return math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))

    def _score(self, groups: list[list[str]], doc: dict, lang: str) -> tuple[float, int, float]:
        """BM25 over expanded tokens; matched = concepts hit; coverage = IDF-weighted share of concepts hit."""
        score, matched, counted = 0.0, 0, set()
        avgdl = self._avgdl[lang]
        weight_total = weight_hit = 0.0
        for group in groups:
            weight = max(self._idf(t, lang) for t in group)
            weight_total += weight
            hit = False
            for t in group:
                f = doc["tf"].get(t)
                if not f:
                    continue
                hit = True
                if t in counted:
                    continue
                counted.add(t)
                score += self._idf(t, lang) * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * doc["len"] / avgdl))
            if hit:
                matched += 1
                weight_hit += weight
        p = doc["p"]
        score *= AUTHORITY_PRIOR.get(p["authority_level"], 1.0) * DOC_TYPE_PRIOR.get(p["doc_type"], 1.0)
        return score, matched, (weight_hit / weight_total if weight_total else 0.0)

    def _search_lang(self, q: list[list[str]], filters: SearchFilters, lang: str) -> list[Hit]:
        hits = []
        for d in self._docs:
            p = d["p"]
            if p["language"] != lang:
                continue
            if not p["operative"] and not filters.include_not_in_force:
                continue
            if filters.source_keys and p["source_key"] not in filters.source_keys:
                continue
            if filters.doc_types and p["doc_type"] not in filters.doc_types:
                continue
            score, matched, coverage = self._score(q, d, lang)
            if score > 0:
                hits.append(Hit(p, score, matched, coverage=coverage))
        hits.sort(key=lambda h: (-h.score, h.passage["passage_id"]))
        return hits

    def search(self, query: str, filters: SearchFilters, k: int = 8) -> list[Hit]:
        self._ensure_index()
        q = query_groups(query)
        if not q:
            return []
        hits = self._search_lang(q, filters, filters.language)
        if not hits:
            # Same-language edition unavailable: fall back to the other official language, labelled (FR-007).
            other = "fr" if filters.language == "en" else "en"
            hits = self._search_lang(q, filters, other)
            for h in hits:
                h.language_fallback = True
        return hits[:k]

    def by_ref(self, source_key: str, ref: str, language: str) -> dict | None:
        self._ensure_index()
        for d in self._docs:
            p = d["p"]
            if p["source_key"] == source_key and p.get("ref") == ref and p["language"] == language and p["operative"]:
                return p
        return None
