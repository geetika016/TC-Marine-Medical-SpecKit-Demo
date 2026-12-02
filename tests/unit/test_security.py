"""Regression tests for the security assessment fixes (SECURITY-REVIEW.md)."""
from pathlib import Path

import pytest

from marine import create_app

OWNER = {"X-Demo-Role": "content_owner"}
REVIEWER = {"X-Demo-Role": "reviewer"}


@pytest.fixture()
def prod_like_client(tmp_path: Path):
    """Demo roles disabled: the default when MARINE_DEMO_ROLES is not set."""
    app = create_app({"TESTING": True, "DEMO_ROLES": False, "DATABASE": str(tmp_path / "p.db")})
    return app.test_client()


def test_sec01_header_roles_ignored_unless_demo_roles_enabled(prod_like_client):
    assert prod_like_client.get("/api/review/flags", headers=REVIEWER).status_code == 403
    assert prod_like_client.post("/api/sources/refresh", headers=OWNER).status_code == 403
    assert prod_like_client.post("/api/sources/csa-2001:en/retire", headers=OWNER).status_code == 403
    assert 'id="role"' not in prod_like_client.get("/").get_data(as_text=True)


def test_sec01_demo_roles_off_by_default(monkeypatch, tmp_path):
    monkeypatch.delenv("MARINE_DEMO_ROLES", raising=False)
    app = create_app({"DATABASE": str(tmp_path / "d.db")})
    assert app.config["DEMO_ROLES"] is False


def test_sec01_audit_records_unauthenticated_demo_actor(app, client):
    client.post("/api/sources/ssb-05-2022:en/retire", headers=OWNER)
    unit = next(u for u in client.get("/api/sources").get_json() if u["unit_id"] == "ssb-05-2022:en")
    assert any("demo-role:content_owner (unauthenticated)" in (v["approved_by"] or "") for v in unit["version_history"])


def test_sec02_filters_are_whitelisted_and_validated(client):
    bad = [
        {"source_keys": ["not-a-source"]},
        {"doc_types": ["<script>"]},
        {"include_not_in_force": "yes"},
        {"unexpected": 1},
        ["not", "an", "object"],
    ]
    for f in bad:
        assert client.post("/api/ask", json={"question": "medical certificate", "filters": f}).status_code == 400, f
    ok = client.post("/api/ask", json={"question": "medical certificate master",
                                       "filters": {"source_keys": ["mpr"], "doc_types": ["legislation"]}})
    assert ok.status_code == 200
    step = next(s for s in ok.get_json()["trace"] if s["tool"] == "retrieve_guidance")
    assert '"source_keys": ["mpr"]' in step["input"]


def test_sec03_security_headers_and_nonce(client):
    resp = client.get("/")
    csp = resp.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp and "frame-ancestors 'none'" in csp and "'unsafe-inline'" not in csp
    nonce = csp.split("'nonce-")[1].split("'")[0]
    html = resp.get_data(as_text=True)
    assert f'<script nonce="{nonce}">' in html and f'<style nonce="{nonce}">' in html
    assert 'style="' not in html
    assert resp.headers["X-Content-Type-Options"] == "nosniff" and resp.headers["X-Frame-Options"] == "DENY"
    assert client.get("/healthz").headers["X-Content-Type-Options"] == "nosniff"


def test_sec04_links_are_https_only_in_client(client):
    assert "protocol === \"https:\"" in client.get("/").get_data(as_text=True)


def test_sec05_curator_refuses_non_allowlisted_redirects():
    import importlib.util
    spec = importlib.util.spec_from_file_location("curate", Path(__file__).parents[2] / "tools" / "curate_corpus.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    handler = mod._AllowListRedirects({"laws-lois.justice.gc.ca"})
    with pytest.raises(PermissionError):
        handler.redirect_request(None, None, 302, "Found", {}, "http://laws-lois.justice.gc.ca/x")
    with pytest.raises(PermissionError):
        handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/x")
    with pytest.raises(PermissionError):
        mod.fetch("https://evil.example/x", {"https://laws-lois.justice.gc.ca/a"}, None, "x")


def test_sec06_trusted_hosts_when_demo_roles(app, client):
    assert app.config["TRUSTED_HOSTS"] == ["127.0.0.1", "localhost"]
    assert client.get("/healthz", headers={"Host": "attacker.example"}).status_code == 400
