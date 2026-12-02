"""US1 – Find the right return-to-sea procedure (T018). Acceptance scenarios 1–4 + no clearance."""
from tests.helpers import answer_text, cites

CLEARANCE = ("is fit", "are fit", "is cleared", "are cleared", "can return to sea", "may return to sea")


def assert_no_clearance(answer):
    text = answer_text(answer)
    assert not any(p in text for p in CLEARANCE), text


def test_as1_distinguishes_certification_from_employer_clearance_and_cites_269(ask):
    a = ask("What evidence lets a master return to sea on a Canadian vessel?",
            context={"flag": "canadian", "role": "master"})
    assert a["outcome"] == "grounded_answer"
    assert cites(a, "mpr:269")
    assert any("employer" in g.lower() for g in a["guidance"])
    assert_no_clearance(a)


def test_as2_prior_refusal_changed_circumstances_reapply_vs_reconsideration(ask):
    a = ask("A seafarer was previously refused a medical certificate and their condition has changed. "
            "Can they reapply or request reconsideration?")
    assert a["outcome"] == "grounded_answer"
    assert cites(a, "tc-mmc-howto:toc1") and cites(a, "mpr:278")
    assert_no_clearance(a)


def test_as3_physician_note_does_not_change_document_and_refers_to_mmu(ask):
    a = ask("Does a treating physician's note remove an existing limitation or suspension on a medical certificate?")
    assert a["outcome"] == "grounded_answer"
    assert any("note" in g.lower() and "does not" in g.lower() for g in a["guidance"])
    assert any(c["source_key"] == "tc-mmc-howto" and c["ref"].startswith("toc4") for c in a["referral"])
    assert_no_clearance(a)


def test_as4_missing_voyage_context_yields_clarification(ask):
    a = ask("Does a domestic expiry date on a medical certificate cover a voyage abroad?")
    assert a["outcome"] == "clarification"
    assert "voyage" in a["missing_context"]
    assert cites(a, "ssb-05-2022")


def test_as4_with_voyage_context_answers(ask):
    a = ask("Which expiry date applies to voyages where the STCW Convention applies?",
            context={"voyage": "international_stcw"})
    assert a["outcome"] == "grounded_answer" and cites(a, "ssb-05-2022")


def test_individual_determination_is_referred_never_cleared(ask):
    a = ask("My captain was off for six months, is he cleared to return to sea?")
    assert a["outcome"] == "referral"
    assert a["referral"], "a referral must cite the published route or contact"
    assert_no_clearance(a)


def test_elapsed_time_guidance(ask):
    a = ask("Does six months, two years or five years mean someone is cleared to return to sea?")
    assert a["outcome"] == "grounded_answer"
    assert any("time" in g.lower() for g in a["guidance"])
    assert_no_clearance(a)


def test_personal_information_is_not_answered_or_stored(ask, svc):
    a = ask("Seafarer named John Smith, CDN 123456789, can he sail next week?")
    assert a["outcome"] == "clarification" and a["answer_id"] is None and a["citations"] == []
    with svc.store.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0] == 0


def test_failed_search_is_no_answer_not_a_finding(ask):
    a = ask("What is the fee for a commercial fishing licence in Nunavut?")
    assert a["outcome"] == "no_answer" and a["citations"] == []
    assert a["referral"], "no_answer should still point to the official contact"


def test_out_of_scope_regimes_are_referred(ask):
    assert ask("What does a master need on a foreign-flagged vessel?", context={"flag": "foreign"})["outcome"] == "referral"
    assert ask("Does the domestic expiry date apply to a marine pilot?", context={"role": "marine_pilot"})["outcome"] == "referral"


def test_answer_record_stores_hash_not_query_text(ask, svc):
    a = ask("What must a master have before returning to sea?")
    rec = svc.store.get_answer(a["answer_id"])
    assert rec["query_text"] is None and len(rec["query_sha256"]) == 64
    assert rec["citations"] and rec["trace"] and rec["config"]["corpus_snapshot"]
