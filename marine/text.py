"""Bilingual tokenizer, query expansion and language detection (T008, research R3)."""
from __future__ import annotations

import re
import unicodedata

STOP_EN = set("""
a an and are as at be been but by can could did do does for from had has have he her his how i if in
into is it its may me might must my no not of on or our she should so than that the their them then
there these they this those to was we were what when where which who whom why will with would you your
someone something anyone any about after before over under up out more most also only own same such
lets let tell please leave mean means
""".split())

STOP_FR = set("""
a au aux avec ce ces cet cette d dans de des du elle elles en est et etre eu il ils je l la le les leur
leurs lui ma mais me meme mes moi mon ne nos notre nous on ou par pas pour qu que quel quelle quels qui
s sa sans se ses si son sont sur ta te tes toi ton tu un une vos votre vous y peut peuvent doit doivent
quoi quand comment apres avant tout tous toute toutes conge signifie signifient
""".split())

FR_MARKERS = {
    "le", "la", "les", "des", "du", "une", "est", "que", "qui", "pour", "dans", "avec", "pas", "quels",
    "quelle", "quelles", "quel", "certificat", "medical", "navigant", "capitaine", "apres", "peut", "doit",
}
EN_MARKERS = {
    "the", "is", "what", "which", "does", "do", "after", "with", "for", "who", "certificate", "master",
    "can", "must", "how", "medical", "seafarer", "return",
}

SUFFIXES = (
    "issements", "issement", "ations", "ation", "ements", "ement", "ments", "ment", "ities", "ity",
    "ions", "ion", "ing", "ies", "ees", "ee", "es", "ed", "er", "s", "e", "x",
)

# Query-time expansion of folded, unstemmed words: a small, owner-maintainable EN/FR domain thesaurus
# that maps how staff ask questions to the vocabulary used in the sources.
SYNONYMS = {
    "captain": ["master", "seafarer"], "skipper": ["master", "seafarer"], "master": ["seafarer"],
    "capitaine": ["capitaine", "navigant"], "seafarer": ["seafarer"],
    "sea": ["seafarer", "service"], "mer": ["navigant", "service"],
    "return": ["employ", "service"], "returning": ["employ", "service"], "back": ["employ"],
    "reprendre": ["employer", "emploi", "service"], "retour": ["employer", "emploi", "service"],
    "retourner": ["employer", "emploi", "service"],
    "have": ["hold", "produce"], "need": ["hold", "produce", "require"], "needs": ["hold", "produce", "require"],
    "evidence": ["certificate", "document", "attest"], "preuve": ["certificat", "document", "attester"],
    "detenir": ["detenir", "titulaire", "presente", "produire", "produise", "certificat"],
    "avoir": ["detenir", "titulaire", "presente"],
    "remove": ["reconsideration", "review"], "removes": ["reconsideration", "review"], "lift": ["reconsideration", "review"],
    "leve": ["reexaminer", "revision"], "lever": ["reexaminer", "revision"],
    "months": ["validity", "expiry"], "years": ["validity", "expiry"], "mois": ["validite", "expiration"],
    "ans": ["validite", "expiration"], "annees": ["validite", "expiration"],
    "suspended": ["suspend", "suspension"], "suspend": ["suspension"], "suspendu": ["suspension", "suspendre"],
    "reconsideration": ["reconsideration", "reexaminer"], "reconsider": ["reconsideration"],
    "reexamen": ["reexaminer"], "reexaminer": ["reexamen"], "reconsiderer": ["reexaminer"],
    "doctor": ["physician"], "doctors": ["physician"], "medecin": ["medecin"],
    "cleared": ["fit"], "clearance": ["fit"], "apte": ["aptitude"],
    "expiry": ["expiry", "validity", "expire"], "expire": ["expiry", "validity"], "expires": ["expiry"],
    "validity": ["valid", "expiry"], "expiration": ["expiration", "validite"], "validite": ["valide", "expiration"],
    "abroad": ["international", "stcw"], "etranger": ["international", "stcw"],
    "unfit": ["unfit", "refusal"], "inapte": ["inapte", "refus"],
    "limitation": ["limitation", "limitations"], "limitations": ["limitation"], "restriction": ["restrictions", "limitation"],
    "restrictions": ["restriction"], "refused": ["refusal", "refuse"], "refuse": ["refusal"],
    "deadline": ["within", "days"], "delai": ["delai", "jours"], "delais": ["delai", "jours"],
    "appeal": ["review", "tribunal"], "contester": ["contester", "revision", "tribunal"],
    "note": ["note"], "illness": ["condition", "medical"], "maladie": ["maladie", "etat"],
    "colour": ["color", "colour", "farnsworth"], "color": ["colour", "farnsworth"],
    "couleurs": ["couleurs", "farnsworth"], "daltonisme": ["couleurs", "farnsworth"],
}


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower().replace("’", "'")


def stem(word: str) -> str:
    if len(word) <= 4 or word[0].isdigit():
        return word
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word


def raw_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", fold(text))


def tokens(text: str) -> list[str]:
    return [stem(w) for w in raw_words(text) if w not in STOP_EN and w not in STOP_FR and len(w) > 1]


def query_groups(text: str) -> list[list[str]]:
    """One group per meaningful query word: [stem] + stems of its domain synonyms.

    Grounding is judged on how many groups (concepts) a passage matches, so synonym expansion
    improves recall without letting a single concept look like broad coverage.
    """
    groups: list[list[str]] = []
    seen_heads: set[str] = set()
    for w in raw_words(text):
        is_stop = w in STOP_EN or w in STOP_FR or len(w) <= 1
        if is_stop and w not in SYNONYMS:
            continue
        syns = [stem(s) for s in raw_words(" ".join(SYNONYMS.get(w, [])))]
        head = syns[0] if is_stop else stem(w)
        if head in seen_heads:
            continue
        seen_heads.add(head)
        group = [head] + [s for s in syns if s != head]
        groups.append(list(dict.fromkeys(group)))
    return groups


def query_tokens(text: str) -> list[str]:
    out: list[str] = []
    for g in query_groups(text):
        out.extend(t for t in g if t not in out)
    return out


def detect_language(text: str, default: str = "en") -> str:
    folded = fold(text)
    words = re.findall(r"[a-z]+", folded)
    fr = sum(w in FR_MARKERS for w in words) + 2 * len(re.findall(r"[éèêàçùâîô]", text.lower()))
    en = sum(w in EN_MARKERS for w in words)
    if fr == en:
        return default
    return "fr" if fr > en else "en"
