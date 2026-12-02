"""US4 – Report and investigate a wrong answer (T038). FR-009, SC-005 (part 2), FR-010 retention."""
import datetime as dt
import shutil

from marine.config import MIRROR_DIR

STAFF, OWNER, REVIEWER = ({"X-Demo-Role": r} for r in ("staff", "content_owner", "reviewer"))
Q = "Which expiry date applies to voyages where the STCW Convention applies?"


def ask_ssb(client):
    return client.post("/api/ask", json={"question": Q, "context": {"voyage": "international_stcw"}}).get_json()


def test_flag_and_review_with_version_trace_after_source_replacement(app, client):
    a = ask_ssb(client)
    cited_before = {c["version_id"] for c in a["citations"]}
    resp = client.post(f"/api/answers/{a['answer_id']}/feedback", headers=STAFF,
                       json={"kind": "outdated", "note": "Bulletin may have been replaced", "query_text": Q})
    assert resp.status_code == 201

    # Replace the cited bulletin, then investigate.
    shutil.copy(MIRROR_DIR / "_demo" / "ssb-05-2022.en.changed.json", app.config["TEST_MIRROR"] / "ssb-05-2022.en.json")
    pending = next(r["version_id"] for r in client.post("/api/sources/refresh", headers=OWNER).get_json()
                   if r["unit_id"] == "ssb-05-2022:en")
    client.post(f"/api/sources/versions/{pending}/approve", headers=OWNER)

    flags = client.get("/api/review/flags", headers=REVIEWER).get_json()
    assert flags[0]["answer_id"] == a["answer_id"] and flags[0]["query_text"] == Q and "outdated" in flags[0]["kinds"]
    detail = client.get(f"/api/review/answers/{a['answer_id']}", headers=REVIEWER).get_json()
    versions = {v["version_id"]: v for v in detail["cited_versions"]}
    assert set(versions) == cited_before
    assert versions["ssb-05-2022:en@1"]["approval_status"] == "retired"  # cited-at-answer-time version still traceable
    assert detail["cited_passages"] and detail["feedback"][0]["kind"] == "outdated"
    assert detail["config"]["corpus_snapshot"] and detail["config"]["app_version"] and detail["trace"]


def test_review_records_are_reviewer_only(client):
    a = ask_ssb(client)
    client.post(f"/api/answers/{a['answer_id']}/feedback", json={"kind": "incorrect"})
    for h in (STAFF, OWNER, {}):
        assert client.get("/api/review/flags", headers=h).status_code == 403
        assert client.get(f"/api/review/answers/{a['answer_id']}", headers=h).status_code == 403


def test_feedback_rejects_personal_information_and_bad_input(client):
    a = ask_ssb(client)
    url = f"/api/answers/{a['answer_id']}/feedback"
    assert client.post(url, json={"kind": "incorrect", "note": "Ask Mr. Tremblay at 613-555-0199"}).status_code == 400
    assert client.post(url, json={"kind": "wrong"}).status_code == 400
    assert client.post("/api/answers/does-not-exist/feedback", json={"kind": "incorrect"}).status_code == 404


def test_query_text_kept_only_when_flagged_and_matching(client, svc):
    a = ask_ssb(client)
    assert svc.store.get_answer(a["answer_id"])["query_text"] is None
    client.post(f"/api/answers/{a['answer_id']}/feedback", json={"kind": "unsupported", "query_text": "something else"})
    assert svc.store.get_answer(a["answer_id"])["query_text"] is None
    client.post(f"/api/answers/{a['answer_id']}/feedback", json={"kind": "unsupported", "query_text": Q})
    assert svc.store.get_answer(a["answer_id"])["query_text"] == Q


def test_purge_after_retention_window(client, svc):
    a = ask_ssb(client)
    client.post(f"/api/answers/{a['answer_id']}/feedback", json={"kind": "incorrect"})
    assert svc.store.purge(now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=89)) == 0
    assert svc.store.purge(now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=91)) == 1
    assert svc.store.get_answer(a["answer_id"]) is None
    with svc.store.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 0
