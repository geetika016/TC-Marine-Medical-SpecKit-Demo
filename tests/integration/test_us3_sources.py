"""US3 – Keep the source set current (T032). SC-003, SC-005 (part 1)."""
import json
import shutil

from marine.config import MIRROR_DIR

OWNER = {"X-Demo-Role": "content_owner"}
SSB_Q = {"question": "Which expiry date applies to voyages where the STCW Convention applies?",
         "context": {"voyage": "international_stcw"}, "filters": {"source_keys": ["ssb-05-2022"]}}


def ssb_versions(answer):
    return {c["version_id"] for c in answer["citations"] if c["source_key"] == "ssb-05-2022"}


def use_demo_change(app):
    shutil.copy(MIRROR_DIR / "_demo" / "ssb-05-2022.en.changed.json", app.config["TEST_MIRROR"] / "ssb-05-2022.en.json")


def test_refresh_unchanged_by_default(client):
    results = client.post("/api/sources/refresh", headers=OWNER).get_json()
    assert results and all(r["result"] == "unchanged" for r in results)


def test_changed_source_is_pending_and_not_used_until_approved(app, client):
    use_demo_change(app)
    results = {r["unit_id"]: r for r in client.post("/api/sources/refresh", headers=OWNER).get_json()}
    assert results["ssb-05-2022:en"]["result"] == "changed_pending"
    pending = results["ssb-05-2022:en"]["version_id"]
    assert ssb_versions(client.post("/api/ask", json=SSB_Q).get_json()) == {"ssb-05-2022:en@1"}

    assert client.post(f"/api/sources/versions/{pending}/approve", headers=OWNER).status_code == 200
    assert ssb_versions(client.post("/api/ask", json=SSB_Q).get_json()) == {pending}
    units = {u["unit_id"]: u for u in client.get("/api/sources").get_json()}
    hist = {v["version_id"]: v["approval_status"] for v in units["ssb-05-2022:en"]["version_history"]}
    assert hist == {"ssb-05-2022:en@1": "retired", pending: "approved"}
    assert client.post(f"/api/sources/versions/{pending}/approve", headers=OWNER).status_code == 409


def test_reject_pending_keeps_current(app, client):
    use_demo_change(app)
    pending = next(r["version_id"] for r in client.post("/api/sources/refresh", headers=OWNER).get_json()
                   if r["unit_id"] == "ssb-05-2022:en")
    assert client.post(f"/api/sources/versions/{pending}/reject", headers=OWNER).status_code == 200
    assert ssb_versions(client.post("/api/ask", json=SSB_Q).get_json()) == {"ssb-05-2022:en@1"}


def test_retired_source_is_no_longer_cited(client):
    assert client.post("/api/sources/ssb-05-2022:en/retire", headers=OWNER).status_code == 200
    a = client.post("/api/ask", json=SSB_Q).get_json()
    assert all(c["language"] != "en" or c["source_key"] != "ssb-05-2022" for c in a["citations"])


def test_failed_refresh_is_visible_with_reason_and_last_success(app, client):
    client.post("/api/sources/refresh", headers=OWNER)  # establishes a last success
    (app.config["TEST_MIRROR"] / "csa-2001.en.json").unlink()
    results = {r["unit_id"]: r for r in client.post("/api/sources/refresh", headers=OWNER).get_json()}
    assert results["csa-2001:en"]["result"] == "failed" and "not found" in results["csa-2001:en"]["reason"]
    unit = next(u for u in client.get("/api/sources").get_json() if u["unit_id"] == "csa-2001:en")
    assert unit["stale"] and unit["last_failure_reason"] and unit["last_success_at"]
    assert unit["current_version"]["version_id"] == "csa-2001:en@1"  # still in use, flagged
    a = client.post("/api/ask", json={"question": "Can the Minister suspend or cancel a Canadian maritime document?",
                                      "filters": {"source_keys": ["csa-2001"]}}).get_json()
    assert a["citations"] and all(c["stale"] for c in a["citations"])


def test_corrupt_snapshot_fails_verification(app, client):
    (app.config["TEST_MIRROR"] / "mpr.fr.json").write_text("{not json", encoding="utf-8")
    r = next(r for r in client.post("/api/sources/refresh", headers=OWNER).get_json() if r["unit_id"] == "mpr:fr")
    assert r["result"] == "failed" and "could not be read" in r["reason"]


def test_not_in_force_version_is_never_operative(app, client):
    shutil.copy(MIRROR_DIR / "_demo" / "mpr.en.proposed.json", app.config["TEST_MIRROR"] / "mpr.en.json")
    pending = next(r["version_id"] for r in client.post("/api/sources/refresh", headers=OWNER).get_json()
                   if r["unit_id"] == "mpr:en")
    assert client.post(f"/api/sources/versions/{pending}/approve", headers=OWNER).status_code == 200
    q = {"question": "Within how many days can a seafarer request reconsideration of a provisional decision?"}
    a = client.post("/api/ask", json=q).get_json()
    assert all(c["version_id"] != pending for c in a["citations"])
    assert any(c["version_id"] == "mpr:en@1" for c in a["citations"])
    cmp = client.post("/api/ask", json={**q, "filters": {"include_not_in_force": True}}).get_json()
    proposed = [c for c in cmp["citations"] if c["version_id"] == pending]
    assert proposed and all(c["comparison"] and any("Not in force" in n for n in c["notes"]) for c in proposed)


def test_only_content_owner_can_manage_sources(client):
    for role in ("staff", "reviewer"):
        h = {"X-Demo-Role": role}
        assert client.post("/api/sources/refresh", headers=h).status_code == 403
        assert client.post("/api/sources/versions/x@1/approve", headers=h).status_code == 403
        assert client.post("/api/sources/csa-2001:en/retire", headers=h).status_code == 403
    assert client.get("/api/sources").status_code == 200
