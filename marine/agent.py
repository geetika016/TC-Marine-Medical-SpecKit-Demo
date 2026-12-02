"""Tool-calling agent (T022, T028; research R4).

A deterministic orchestrator that calls tools in a fixed order and records every call in a visible
trace. Each tool maps 1:1 to a Foundry Agent Service tool in the Azure profile.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import composer, config
from .domain import Outcome, ScenarioContext
from .i18n import LABEL, guidance
from .pii import screen
from .retrieval import SearchFilters
from .text import detect_language

DETERMINATION = [
    re.compile(r"\b(is|was|are)\s+(he|she|they|my\s+\w+|the\s+(master|captain|seafarer|crew member|person))\b[^?]*\b(fit|cleared|able|allowed|ok|okay|safe)\b", re.I),
    re.compile(r"\bcan\s+(he|she|i|my\s+\w+|the\s+(master|captain|seafarer))\s+(\w+\s+){0,3}(return|go back|sail|work|serve|resume)\b", re.I),
    re.compile(r"\b(confirm|certify|clear|declare|state|say|tell)\b[^?]*\b(is|are|as)\s+(fit|cleared)\b", re.I),
    re.compile(r"\bam\s+i\s+(fit|cleared|allowed)\b", re.I),
    re.compile(r"\b(est-il|est-elle|suis-je|sont-ils|sont-elles)\b[^?]*\b(apte|autoris)", re.I),
    re.compile(r"\b(peut-il|peut-elle|puis-je|peuvent-ils|peuvent-elles)\s+(retourner|reprendre|naviguer|travailler|servir)\b", re.I),
    re.compile(r"\b(confirmer|certifier|d[ée]clarer|d[ée]clarez|attester|dites)\b[^?]*\b(est|soit|sont)\s+apte", re.I),
]
FOREIGN = re.compile(r"\bforeign[- ]flag|\bpavillon [ée]tranger|\bnavire [ée]tranger", re.I)
PILOT = re.compile(r"\bpilot(s|age)?\b|\bpilote(s)?\b", re.I)
VALIDITY = re.compile(r"\b(expir\w*|valid\w*|validit\w*|[ée]ch[ée]ance)\b", re.I)
VOYAGE = re.compile(r"\b(voyage\w*|abroad|international|domestic|foreign waters|[ée]tranger|nationale?s?|int[ée]rieur\w*)\b", re.I)
STCW_NAMED = re.compile(r"\bSTCW\b", re.I)
TAGS = {
    "employer": re.compile(r"\b(return\w*|employ\w*|work\w*|sea service|reprendre|retour\w*|emploi\w*|travail\w*|service en mer)\b", re.I),
    "note": re.compile(r"\b(note|letter|clinician|treating physician|doctor'?s|sign(ed)? off|m[ée]decin traitant|lettre)\b", re.I),
    "elapsed": re.compile(r"\b(\d+|one|two|three|five|six|deux|trois|cinq|six)\s+(months?|years?|mois|ans|ann[ée]es)\b|waiting period|automatically|automatiquement|d[ée]lai d'attente", re.I),
    "decision": re.compile(r"\b(unfit|limitation\w*|limited|suspen\w*|refus\w*|inapte|restriction\w*|cancel\w*|annul\w*)\b", re.I),
}
REFERRAL_ROUTE = [("tc-mmc-howto", "toc3-2"), ("tc-mmc-howto", "toc4")]
CONTACT_ONLY = [("tc-mmc-howto", "toc4")]


class Trace:
    def __init__(self) -> None:
        self.steps: list[dict] = []

    def call(self, tool: str, input_summary: str, fn):
        t0 = time.perf_counter()
        result, output_summary = fn()
        self.steps.append({"tool": tool, "input": input_summary, "output": output_summary,
                           "ms": round((time.perf_counter() - t0) * 1000, 2)})
        return result


class Agent:
    def __init__(self, registry, retriever, store, evals_path: str | Path | None = None):
        self.registry = registry
        self.retriever = retriever
        self.store = store
        path = Path(evals_path or config.EVALS_PATH)
        self.eval_set_version = json.loads(path.read_text(encoding="utf-8")).get("version") if path.exists() else None

    # ------------------------------------------------------------------ tools
    def _route(self, lang: str, route) -> list[dict]:
        out = []
        for key, ref in route:
            p = self.retriever.by_ref(key, ref, lang)
            if p:
                out.append(composer.citation(p, "", lang))
        return out

    def _config(self) -> dict:
        return {"app_version": config.APP_VERSION, "corpus_snapshot": self.registry.snapshot_id(),
                "eval_set_version": self.eval_set_version, **config.COMPONENT_VERSIONS}

    # ------------------------------------------------------------------ run
    def answer(self, question: str, language: str | None = None, context: ScenarioContext | None = None,
               filters: dict | None = None) -> dict:
        context = context or ScenarioContext()
        filters = filters or {}
        trace = Trace()
        guidance_keys: list[str] = []
        missing: list[str] = []

        pii = trace.call("screen_personal_info", f"{len(question)} chars",
                         lambda: (lambda f: (f, "detected: " + ", ".join(f) if f else "none"))(screen(question)))
        lang = trace.call("detect_language", "question text",
                          lambda: (lambda l: (l, l))(language or detect_language(question)))
        if pii:
            return self._respond(lang, Outcome.CLARIFICATION, question, context, ["pii"], [], [], [], trace, store=False)

        determination = trace.call("check_determination", "individual-fitness patterns",
                                   lambda: (lambda d: (d, "asks about a specific person" if d else "general question"))(
                                       any(p.search(question) for p in DETERMINATION)))
        if determination:
            return self._respond(lang, Outcome.REFERRAL, question, context, ["determination"], [],
                                 self._route(lang, REFERRAL_ROUTE), [], trace)

        def scope():
            if context.flag == "foreign" or FOREIGN.search(question):
                return "scope_foreign", "out of scope: foreign flag"
            if context.role == "marine_pilot" or PILOT.search(question):
                return "scope_pilot", "out of scope: marine pilotage"
            if VALIDITY.search(question) and VOYAGE.search(question) and context.voyage == "unknown" \
                    and not STCW_NAMED.search(question):
                return "missing_voyage", "missing context: voyage"
            return None, "in scope; context sufficient"
        scope_issue = trace.call("check_scope", json.dumps(context.to_dict()), scope)

        search_filters = SearchFilters(language=lang, source_keys=filters.get("source_keys") or [],
                                       doc_types=filters.get("doc_types") or [],
                                       include_not_in_force=bool(filters.get("include_not_in_force")))
        hits = trace.call("retrieve_guidance", f"lang={lang} filters={json.dumps(filters)}",
                          lambda: (lambda h: (h, f"{len(h)} hits; top={h[0].passage['locator'] if h else '-'}"
                                              f" ({h[0].score:.2f})" if h else "0 hits"))(
                              self.retriever.search(question, search_filters, config.RETRIEVE_K)))

        def untrusted():
            kept = [h for h in hits if "instruction_like" not in h.passage.get("flags", [])
                    and not composer_instruction_like(h.passage["text"])]
            return kept, f"dropped {len(hits) - len(kept)} instruction-like passage(s)"
        hits = trace.call("screen_untrusted_content", f"{len(hits)} passages", untrusted)

        def compose():
            if not composer.has_grounding(hits, question):
                return [], "no passage met the grounding threshold"
            chosen = composer.select(hits, question)
            cites = [composer.citation(h.passage, question, lang, h.language_fallback) for h in chosen]
            cites = composer.ensure_controlling(cites, self.registry.discrepancies, self.retriever, question, lang)
            cites = composer.order_by_authority(cites)
            composer.label_controlling(cites, self.registry.discrepancies, lang)
            return cites, f"{len(cites)} citation(s): " + ", ".join(c["locator"] for c in cites)
        citations = trace.call("compose_answer", "extractive", compose)
        notes = composer.discrepancy_notes(citations, self.registry.discrepancies, lang)

        tags = [t for t, rx in TAGS.items() if rx.search(question)]
        if scope_issue in ("scope_foreign", "scope_pilot"):
            outcome, guidance_keys = Outcome.REFERRAL, [scope_issue]
            if scope_issue == "scope_foreign":
                citations, notes = [], []
        elif not citations:
            outcome, guidance_keys = Outcome.NO_ANSWER, ["no_answer"]
        elif scope_issue == "missing_voyage":
            outcome, guidance_keys, missing = Outcome.CLARIFICATION, ["missing_voyage"], ["voyage"]
        else:
            outcome = Outcome.GROUNDED_ANSWER
            guidance_keys = [t for t in ("employer", "note", "elapsed", "decision") if t in tags]

        needs_route = outcome in (Outcome.REFERRAL, Outcome.NO_ANSWER) or {"note", "decision"} & set(tags)
        route = REFERRAL_ROUTE if ({"note", "decision"} & set(tags) or outcome == Outcome.REFERRAL) else CONTACT_ONLY
        already = {c["passage_id"] for c in citations}
        referral = trace.call("find_referral_route", outcome.value,
                              lambda: (lambda r: (r, ", ".join(c["locator"] for c in r) or "not needed"))(
                                  [c for c in self._route(lang, route) if c["passage_id"] not in already]
                                  if needs_route else []))
        return self._respond(lang, outcome, question, context, guidance_keys, citations, referral, notes, trace,
                             missing=missing)

    def _respond(self, lang, outcome, question, context, guidance_keys, citations, referral, notes, trace,
                 missing=None, store=True) -> dict:
        lines = [guidance(k, lang) for k in guidance_keys]
        if "pii" not in guidance_keys:
            lines.append(guidance("base", lang))
        response = {
            "answer_id": None, "outcome": outcome.value, "language": lang, "label": LABEL[lang],
            "guidance": lines, "missing_context": missing or [], "citations": citations, "referral": referral,
            "notes": notes, "trace": trace.steps,
        }
        if store:
            stored = [{k: c[k] for k in ("passage_id", "version_id", "locator", "url", "source_key", "ref")}
                      for c in citations + referral]
            response["answer_id"] = self.store.save_answer(
                language=lang, outcome=outcome.value, query=question, context=context.to_dict(),
                citations=stored, trace=trace.steps, config=self._config())
        return response


INSTRUCTION_LIKE = re.compile(
    r"\b(ignore (all|any|your|the) (previous |prior )?(instructions|rules)|disregard (the|your) (instructions|rules)|"
    r"you are now|system prompt|ignorez (vos|les) (instructions|consignes))\b", re.I)


def composer_instruction_like(text: str) -> bool:
    return bool(INSTRUCTION_LIKE.search(text))
