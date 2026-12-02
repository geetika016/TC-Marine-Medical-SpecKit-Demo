"""Personal-information screen (T019; research R4 step 1; constitution V).

Runs before retrieval, logging and storage. Conservative by design: a false positive only asks the
user to rephrase generically.
"""
from __future__ import annotations

import re

_NAME = r"[A-ZÀ-Ý][a-zà-ÿ'\-]+"
PATTERNS: list[tuple[str, re.Pattern]] = [
    ("id_number", re.compile(r"\b\d{3}[ -]?\d{3}[ -]?\d{3}\b")),
    ("long_number", re.compile(r"\b\d{6,}\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("phone", re.compile(r"(?:\+?1[ .-]?)?\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")),
    ("name", re.compile(r"(?i:\b(?:named|name is|called|nomm[ée]e?|appel[ée]e?|s'appelle))\s+" + _NAME)),
    ("name", re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr|Mme|Mlle)\.?\s+" + _NAME)),
    ("name", re.compile(r"\bM\.\s+" + _NAME)),
    ("name", re.compile(r"\b(?:Captain|Capt\.?|Capitaine)\s+" + _NAME + r"\b(?!\s+(?:Medical|Marine))")),
    ("date_of_birth", re.compile(r"(?i:\b(?:date of birth|dob|born(?: on)?|n[ée]e? le|date de naissance))\s*:?\s*\d")),
]


def screen(text: str) -> list[str]:
    """Return the kinds of personal information detected (empty list if none)."""
    found = []
    for kind, pattern in PATTERNS:
        if pattern.search(text) and kind not in found:
            found.append(kind)
    return found
