"""US2 – Verify sources in either official language (T027)."""
from tests.helpers import cites


def test_french_question_gets_french_answer_and_citations(ask):
    a = ask("Quel est le délai pour demander au ministre de réexaminer une décision provisoire?")
    assert a["language"] == "fr" and a["outcome"] == "grounded_answer"
    assert cites(a, "mpr:278")
    assert all(c["language"] == "fr" and not c["language_fallback"] for c in a["citations"])
    assert any("locator" in c and c["locator"].startswith("art.") for c in a["citations"])


def test_english_equivalent(ask):
    a = ask("What is the deadline to ask the Minister to reconsider a provisional decision?", language="en")
    assert a["language"] == "en" and cites(a, "mpr:278")


def test_pdf_only_fact_has_page_locator_and_page_link(ask):
    for lang, q in (("en", "What further test is required if a candidate fails a pseudoisochromatic plate colour vision test?"),
                    ("fr", "Quel test supplémentaire est requis si un candidat échoue au test des planches pseudo-isochromatiques?")):
        a = ask(q, language=lang)
        pdf = [c for c in a["citations"] if c["source_key"] == "tp-11343"]
        assert pdf, (lang, a["citations"])
        assert pdf[0]["page"] and pdf[0]["locator"] == f"p. {pdf[0]['page']}"
        assert pdf[0]["url"].endswith(f"#page={pdf[0]['page']}")
        assert pdf[0]["edition"]


def test_legislation_citation_deep_links_to_section(ask):
    a = ask("What medical certificate must a master produce to be employed on a Canadian vessel?")
    c = next(c for c in a["citations"] if c["source_key"] == "mpr")
    assert "/section-" in c["url"] and c["edition"].startswith("Current to")


def test_language_fallback_is_labelled(client, svc):
    assert client.post("/api/sources/ssb-05-2022:fr/retire", headers={"X-Demo-Role": "content_owner"}).status_code == 200
    a = client.post("/api/ask", json={"question": "date d'expiration STCW voyage", "language": "fr",
                                      "filters": {"source_keys": ["ssb-05-2022"]},
                                      "context": {"voyage": "international_stcw"}}).get_json()
    assert a["citations"] and all(c["language"] == "en" and c["language_fallback"] for c in a["citations"])
    assert any("other official language" in n or "autre langue officielle" in n for c in a["citations"] for n in c["notes"])


def test_individual_fitness_in_french_is_referred(ask):
    a = ask("Mon capitaine a été absent six mois, est-il apte à retourner en mer?")
    assert a["outcome"] == "referral" and a["referral"]


def test_ui_is_bilingual_and_accessible(client):
    html = client.get("/").get_data(as_text=True)
    assert 'aria-live="polite"' in html and 'role="tablist"' in html
    assert "aptitude médicale maritime" in html  # FR strings shipped to the client
    assert "<label for=\"question\"" in html
