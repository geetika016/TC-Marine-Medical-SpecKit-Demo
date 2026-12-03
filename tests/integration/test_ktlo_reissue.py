"""KTLO-001 rehearsal: a bulletin is re-issued at a new location (spec slide: Trigger → Trace → Update spec →
Fix by PR → Prove, record). Runs fully offline against a temp copy of the mirror and allow-list."""
import json
import shutil
from pathlib import Path

import pytest

from marine import create_app
from marine.config import MIRROR_DIR, SOURCES_PATH
from marine.ktlo import render_trace, replay, trace

OWNER, STAFF = {"X-Demo-Role": "content_owner"}, {"X-Demo-Role": "staff"}
Q = {"question": "Which expiry date applies to voyages where the STCW Convention applies?",
     "context": {"voyage": "international_stcw"}}
NEW_EN = "https://tc.canada.ca/sites/default/files/TEST-COPY-2026-11/SSB-05-2022E-r1.pdf"


@pytest.fixture()
def ktlo(tmp_path: Path):
    mirror = tmp_path / "mirror"
    shutil.copytree(MIRROR_DIR, mirror)
    sources = tmp_path / "sources.json"
    shutil.copy(SOURCES_PATH, sources)
    overrides = {"TESTING": True, "DEMO_ROLES": True, "DATABASE": str(tmp_path / "k.db"),
                 "MIRROR_DIR": str(mirror), "SOURCES_PATH": str(sources)}
    app = create_app(overrides)
    return {"app": app, "client": app.test_client(), "mirror": mirror, "sources": sources, "overrides": overrides}


def _reissue(mirror: Path):
    for lang in ("en", "fr"):
        shutil.copy(MIRROR_DIR / "_demo" / "ktlo-001" / f"ssb-05-2022.{lang}.json", mirror / f"ssb-05-2022.{lang}.json")


def _approve_spec_change_in_code(sources: Path):
    """What the agent's PR does: make sources.json match the approved spec register."""
    data = json.loads(sources.read_text(encoding="utf-8"))
    ssb = next(s for s in data["sources"] if s["source_key"] == "ssb-05-2022")
    ssb["approved_url"] = {"en": NEW_EN, "fr": NEW_EN.replace("SSB-05-2022E", "SSB-05-2022F")}
    sources.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def test_ktlo_001_end_to_end(ktlo, tmp_path):
    client = ktlo["client"]

    # 1. Trigger: a staff user flags an answer citing the bulletin; the re-issued bulletin appears at a new location.
    a = client.post("/api/ask", json=Q, headers=STAFF).get_json()
    assert any(c["version_id"] == "ssb-05-2022:en@1" for c in a["citations"])
    client.post(f"/api/answers/{a['answer_id']}/feedback", headers=STAFF,
                json={"kind": "outdated", "note": "Bulletin was re-issued", "query_text": Q["question"]})
    _reissue(ktlo["mirror"])
    results = {r["unit_id"]: r for r in client.post("/api/sources/refresh", headers=OWNER).get_json()}
    assert results["ssb-05-2022:en"]["result"] == "failed"
    assert "not on the approved register" in results["ssb-05-2022:en"]["reason"]
    again = client.post("/api/ask", json=Q, headers=STAFF).get_json()
    assert all(c["stale"] for c in again["citations"] if c["source_key"] == "ssb-05-2022")  # old text kept, flagged

    # 2. Trace: requirements, evaluation cases, tests, flagged answers and versions it touches.
    svc = ktlo["app"].extensions["marine"]
    t = trace("ssb-05-2022", svc.registry, svc.store)
    assert {"M7", "FR-008"} <= {h["ref"] for h in t["spec"]}
    assert "US1-AS4b-en" in t["golden_cases"] and t["tests"]
    assert any(x["flagged"] and "ssb-05-2022:en@1" in x["cited_versions"] for x in t["answers"])
    assert "STALE" in render_trace(t)

    # 3–4. Spec change approved (human gate), then the fix aligns code with the spec (agent PR, human gate).
    _approve_spec_change_in_code(ktlo["sources"])
    app2 = create_app(ktlo["overrides"])  # restart picks up the approved allow-list
    client2, svc2 = app2.test_client(), app2.extensions["marine"]
    results = {r["unit_id"]: r for r in client2.post("/api/sources/refresh", headers=OWNER).get_json()}
    assert results["ssb-05-2022:en"]["result"] == "changed_pending"
    pending = results["ssb-05-2022:en"]["version_id"]
    assert client2.post(f"/api/sources/versions/{pending}/approve", headers=OWNER).status_code == 200

    # 5. Prove, record: saved prompts re-run; versions and approvals logged.
    rows = replay(svc2.agent, svc2.store, "ssb-05-2022")
    assert rows and "ssb-05-2022:en@1" in rows[0]["versions_before"] and pending in rows[0]["versions_after"]
    unit = next(u for u in client2.get("/api/sources").get_json() if u["unit_id"] == "ssb-05-2022:en")
    history = {v["version_id"]: v for v in unit["version_history"]}
    assert history["ssb-05-2022:en@1"]["approval_status"] == "retired"
    assert history[pending]["approval_status"] == "approved" and "content_owner" in history[pending]["approved_by"]
    assert unit["approved_url"] == NEW_EN and not unit["stale"]
