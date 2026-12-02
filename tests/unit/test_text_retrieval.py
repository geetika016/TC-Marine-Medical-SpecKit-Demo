from marine.retrieval import SearchFilters
from marine.text import detect_language, fold, query_tokens, tokens


def test_fold_and_tokens_handle_french_accents():
    assert fold("Réexaminer la décision") == "reexaminer la decision"
    assert "reexamin" in tokens("réexaminer")


def test_stop_words_removed_and_numbers_kept():
    toks = tokens("What is section 275 of the regulations?")
    assert "275" in toks and "the" not in toks and "what" not in toks


def test_query_expansion_maps_captain_to_master():
    from marine.text import stem
    assert stem("master") in query_tokens("my captain")


def test_detect_language():
    assert detect_language("What must a master have before returning to sea?") == "en"
    assert detect_language("Quels documents le capitaine doit-il avoir après un congé de maladie?") == "fr"


def test_bm25_ranks_reconsideration_provision_first(svc):
    hits = svc.retriever.search("reconsideration of a provisional decision within 30 days",
                                SearchFilters(language="en"))
    assert hits and hits[0].passage["source_key"] == "mpr"
    assert any(h.passage["ref"] == "278(1)" for h in hits[:3])


def test_language_filter_and_fallback(svc):
    hits = svc.retriever.search("réexaminer la décision trente jours", SearchFilters(language="fr"))
    assert hits and all(h.passage["language"] == "fr" for h in hits)
    assert not any(h.language_fallback for h in hits)


def test_source_and_doc_type_filters(svc):
    hits = svc.retriever.search("domestic voyage expiry date", SearchFilters(language="en", doc_types=["bulletin"]))
    assert hits and all(h.passage["doc_type"] == "bulletin" for h in hits)
    hits = svc.retriever.search("medical certificate", SearchFilters(language="en", source_keys=["csa-2001"]))
    assert all(h.passage["source_key"] == "csa-2001" for h in hits)
