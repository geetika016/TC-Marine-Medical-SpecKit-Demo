"""Shared assertions for tests and evaluations."""


def cited(answer: dict) -> list[str]:
    """Language-neutral citation keys like 'mpr:269(2)' (citations + referral)."""
    return [f"{c['source_key']}:{c['ref']}" for c in answer["citations"] + answer.get("referral", [])]


def cites(answer: dict, expected: str) -> bool:
    key, _, ref = expected.partition(":")
    for c in answer["citations"] + answer.get("referral", []):
        if c["source_key"] == key and (not ref or str(c["ref"]).startswith(ref)):
            return True
    return False


def answer_text(answer: dict) -> str:
    """All text a user sees except verbatim source excerpts (which may legitimately contain any words)."""
    return " ".join(answer.get("guidance", []) + answer.get("notes", []) + [answer.get("label", "")]).lower()
