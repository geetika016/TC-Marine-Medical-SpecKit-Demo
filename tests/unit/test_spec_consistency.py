"""The spec's Approved source register and the code's allow-list must agree (FR-008, KTLO gate).

This test makes "spec changes first" executable: when the content owner approves a new location in
spec.md, this test fails until the code (data/corpus/sources.json) is updated to match, which is the
fix an agent drafts and a reviewer checks.
"""
import json
import re

from marine.config import SOURCES_PATH
from marine.ktlo import SPEC_PATH


def _spec_register() -> dict[str, set[str]]:
    text = SPEC_PATH.read_text(encoding="utf-8")
    section = text.split("### Approved source register", 1)[1].split("###", 1)[0]
    register: dict[str, set[str]] = {}
    for row in re.findall(r"^\|[^\n]*`([a-z0-9-]+)`[^\n]*\|$", section, flags=re.M):
        line = next(l for l in section.splitlines() if f"`{row}`" in l)
        register[row] = set(re.findall(r"https://\S+?(?=\s*\|)", line))
    return register


def _code_allow_list() -> dict[str, set[str]]:
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))["sources"]
    return {s["source_key"]: set(s["approved_url"].values()) for s in sources}


def test_every_source_in_code_is_in_the_spec_register():
    assert set(_code_allow_list()) == set(_spec_register())


def test_approved_locations_match_between_spec_and_code():
    spec, code = _spec_register(), _code_allow_list()
    mismatches = {k: {"spec": sorted(spec[k]), "code": sorted(code[k])} for k in code if spec.get(k) != code[k]}
    assert not mismatches, f"spec register and sources.json disagree: {mismatches}"


def test_every_source_declares_spec_traceability():
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))["sources"]
    assert all(s.get("spec_refs") and s["spec_refs"][0].startswith("M") for s in sources)
