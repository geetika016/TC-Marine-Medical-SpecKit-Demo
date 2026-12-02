"""Controlling provision first + discrepancy register (T048, constitution III, FR-004)."""

TIER = {"act": 0, "regulation": 0, "tc_guidance": 1, "international_reference": 2}
Q_PROVISIONAL = "How long is a provisional medical certificate valid? Provisional certificates international voyage"


def test_legislation_cited_before_guidance(ask):
    for q in (Q_PROVISIONAL, "What must a master have before returning to sea after medical leave?"):
        tiers = [TIER[c["authority_level"]] for c in ask(q)["citations"]]
        assert tiers == sorted(tiers), q


def test_registered_summary_pulls_in_and_is_labelled_with_controlling_provision(ask):
    a = ask(Q_PROVISIONAL)
    summary = [c for c in a["citations"] if c["source_key"] == "tc-mmc-howto" and c["ref"] == "toc3-1"]
    assert summary, [c["locator"] for c in a["citations"]]
    assert any(c["source_key"] == "mpr" and c["ref"] == "275(3)" for c in a["citations"])
    assert summary[0]["controlling_provision"] == "s. 275(3)"
    assert any(n.startswith("[D-001]") for n in a["notes"])


def test_no_heuristic_controlling_labels(ask):
    a = ask("What must a master have before returning to sea after medical leave?")
    for c in a["citations"]:
        if c["source_key"] == "tp-11343":
            assert "controlling_provision" not in c


def test_registered_discrepancy_is_surfaced(svc):
    from marine.composer import discrepancy_notes
    citations = [
        {"source_key": "tc-mmc-howto", "ref": "toc3-1", "authority_level": "tc_guidance"},
        {"source_key": "mpr", "ref": "275(3)", "authority_level": "regulation"},
    ]
    notes = discrepancy_notes(citations, svc.registry.discrepancies, "en")
    assert notes and "275(3)" in notes[0] and "Flagged for TC" in notes[0]
    assert not discrepancy_notes(citations[:1], svc.registry.discrepancies, "en")
