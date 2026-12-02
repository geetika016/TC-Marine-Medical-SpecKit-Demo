"""Contract tests for POST /api/ask against contracts/openapi.yaml (T016)."""

OUTCOMES = {"grounded_answer", "clarification", "referral", "no_answer"}
CITATION_FIELDS = {"locator", "excerpt", "source_title", "authority_level", "edition", "language", "url", "version_id"}


def test_ask_response_shape(client):
    resp = client.post("/api/ask", json={"question": "What must a master have before returning to sea?"})
    assert resp.status_code == 200
    body = resp.get_json()
    for key in ("answer_id", "outcome", "language", "label", "guidance", "citations", "trace"):
        assert key in body
    assert body["outcome"] in OUTCOMES
    assert body["language"] in {"en", "fr"}
    assert body["citations"], "expected at least one citation"
    for c in body["citations"]:
        assert CITATION_FIELDS <= set(c)
        assert c["authority_level"] in {"act", "regulation", "tc_guidance", "international_reference"}
        assert c["url"].startswith("https://")
    assert all({"tool", "input", "output", "ms"} <= set(step) for step in body["trace"])


def test_ask_rejects_missing_or_oversized_question(client):
    assert client.post("/api/ask", json={}).status_code == 400
    assert client.post("/api/ask", json={"question": "x" * 1001}).status_code == 400


def test_ask_rejects_invalid_context(client):
    resp = client.post("/api/ask", json={"question": "expiry", "context": {"voyage": "moon"}})
    assert resp.status_code == 400


def test_exactly_one_outcome_per_response(ask):
    for q in ("What must a master have?", "fishing licence Nunavut fee", "Is my captain fit?"):
        assert ask(q)["outcome"] in OUTCOMES
