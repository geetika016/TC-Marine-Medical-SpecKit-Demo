"""HTTP API (T023, T031, T034, T040). Contract: specs/002-.../contracts/openapi.yaml."""
from __future__ import annotations

from functools import wraps

from flask import Blueprint, abort, current_app, jsonify, render_template, request

from .domain import FeedbackKind, Role, ScenarioContext
from .i18n import UI
from .pii import screen

bp = Blueprint("marine", __name__)


def svc():
    return current_app.extensions["marine"]


DOC_TYPES = {"legislation", "web_page", "bulletin", "physician_guide"}


def current_role() -> str:
    """Demo-only role switch (research R7). Header roles are honoured ONLY when DEMO_ROLES is
    enabled (env MARINE_DEMO_ROLES=1); otherwise every caller is Staff. Production must take roles
    from a validated Entra ID token instead (SECURITY-REVIEW.md, SEC-01)."""
    if not current_app.config.get("DEMO_ROLES"):
        return Role.STAFF.value
    value = request.headers.get("X-Demo-Role", Role.STAFF.value)
    return value if value in {r.value for r in Role} else Role.STAFF.value


def actor() -> str:
    """Audit identity. Demo roles are unauthenticated, so record them as such (SEC-01)."""
    return f"demo-role:{current_role()} (unauthenticated)"


def validated_filters(raw) -> dict:
    """Whitelist and type-check filters so only validated values reach the agent and its stored trace."""
    if raw in (None, {}):
        return {}
    if not isinstance(raw, dict) or set(raw) - {"source_keys", "doc_types", "include_not_in_force"}:
        abort(400, "filters may only contain source_keys, doc_types and include_not_in_force")
    known = {s["source_key"] for s in svc().registry.units()}
    out: dict = {}
    keys = raw.get("source_keys") or []
    if not isinstance(keys, list) or len(keys) > 10 or any(k not in known for k in keys):
        abort(400, "filters.source_keys must be a list of known source keys")
    types = raw.get("doc_types") or []
    if not isinstance(types, list) or any(t not in DOC_TYPES for t in types):
        abort(400, f"filters.doc_types must be a list drawn from {sorted(DOC_TYPES)}")
    flag = raw.get("include_not_in_force", False)
    if not isinstance(flag, bool):
        abort(400, "filters.include_not_in_force must be a boolean")
    if keys:
        out["source_keys"] = keys
    if types:
        out["doc_types"] = types
    if flag:
        out["include_not_in_force"] = True
    return out


def require_role(*roles: Role):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if current_role() not in {r.value for r in roles}:
                return jsonify(error="forbidden", required=[r.value for r in roles]), 403
            return fn(*args, **kwargs)
        return wrapper
    return deco


@bp.errorhandler(400)
def bad_request(err):
    return jsonify(error=getattr(err, "description", "bad request")), 400


@bp.get("/")
def index():
    return render_template("index.html", ui=UI, demo_roles=bool(current_app.config.get("DEMO_ROLES")))


@bp.get("/healthz")
def healthz():
    return jsonify(status="ok", sources=len(svc().registry.units()))


@bp.post("/api/ask")
def ask():
    body = request.get_json(silent=True) or {}
    question = (body.get("question") or "").strip()
    if not question:
        abort(400, "question is required")
    if len(question) > 1000:
        abort(400, "question must be at most 1000 characters")
    language = body.get("language")
    if language not in (None, "en", "fr"):
        abort(400, "language must be en or fr")
    try:
        context = ScenarioContext.from_dict(body.get("context"))
    except ValueError as exc:
        abort(400, str(exc))
    filters = validated_filters(body.get("filters"))
    return jsonify(svc().agent.answer(question, language, context, filters))


@bp.post("/api/answers/<answer_id>/feedback")
def feedback(answer_id: str):
    body = request.get_json(silent=True) or {}
    kind = body.get("kind")
    if kind not in {k.value for k in FeedbackKind}:
        abort(400, "kind must be incorrect, outdated or unsupported")
    note = (body.get("note") or "").strip() or None
    if note and (len(note) > 500 or screen(note)):
        abort(400, "note must be at most 500 characters and contain no personal information")
    query_text = (body.get("query_text") or "").strip() or None
    if query_text and (len(query_text) > 1000 or screen(query_text)):
        query_text = None
    try:
        fid = svc().store.add_feedback(answer_id, kind, note, query_text)
    except KeyError:
        abort(404)
    return jsonify(feedback_id=fid, answer_id=answer_id), 201


@bp.get("/api/review/flags")
@require_role(Role.REVIEWER)
def review_flags():
    return jsonify(svc().store.flagged_answers())


@bp.get("/api/review/answers/<answer_id>")
@require_role(Role.REVIEWER)
def review_answer(answer_id: str):
    record = svc().store.get_answer(answer_id)
    if record is None:
        abort(404)
    version_ids = sorted({c["version_id"] for c in record["citations"]})
    record["cited_versions"] = [svc().registry.version(v) for v in version_ids]
    record["feedback"] = svc().store.feedback_for(answer_id)
    with svc().store.connect() as conn:
        record["cited_passages"] = [dict(r) for r in conn.execute(
            f"SELECT passage_id, version_id, locator, heading, text, anchor_url FROM passages "
            f"WHERE passage_id IN ({','.join('?' * len(record['citations']))})",
            [c["passage_id"] for c in record["citations"]])] if record["citations"] else []
    return jsonify(record)


@bp.get("/api/sources")
def sources():
    return jsonify(svc().registry.units())


@bp.post("/api/sources/refresh")
@require_role(Role.CONTENT_OWNER)
def refresh():
    return jsonify(svc().registry.refresh())


@bp.post("/api/sources/versions/<path:version_id>/approve")
@require_role(Role.CONTENT_OWNER)
def approve(version_id: str):
    try:
        return jsonify(svc().registry.approve(version_id, by=actor()))
    except KeyError:
        abort(404)
    except ValueError as exc:
        return jsonify(error=str(exc)), 409


@bp.post("/api/sources/versions/<path:version_id>/reject")
@require_role(Role.CONTENT_OWNER)
def reject(version_id: str):
    try:
        return jsonify(svc().registry.reject(version_id, by=actor()))
    except KeyError:
        abort(404)
    except ValueError as exc:
        return jsonify(error=str(exc)), 409


@bp.post("/api/sources/<path:unit_id>/retire")
@require_role(Role.CONTENT_OWNER)
def retire(unit_id: str):
    try:
        n = svc().registry.retire(unit_id, by=actor())
    except KeyError:
        abort(404)
    return jsonify(unit_id=unit_id, retired_versions=n)
