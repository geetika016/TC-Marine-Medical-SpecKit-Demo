"""SourceRegistry: seeding, operative passages and the version lifecycle (T010, T033).

Lifecycle (data-model.md SourceVersion.approval_status):
    refresh detects change -> pending -> approve -> approved -> (newer approved) -> retired
                                   \\-> reject -> retired              \\-> retire -> retired
At most one approved in_force version per unit. Approved versions with another legal_status are
comparison-only and never operative.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .domain import ApprovalStatus, LegalStatus, RefreshResult
from .store import RecordStore, now_iso


def canonical_hash(passages: list[dict]) -> str:
    body = json.dumps([[p["locator"], p["text"]] for p in passages], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def unit_file_name(unit_id: str) -> str:
    return unit_id.replace(":", ".") + ".json"


def _slug(text: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in text).strip("-").lower()


class SourceRegistry:
    def __init__(self, store: RecordStore, sources_path: str | Path, passages_dir: str | Path,
                 mirror_dir: str | Path, discrepancies_path: str | Path):
        self.store = store
        self.sources_path = Path(sources_path)
        self.passages_dir = Path(passages_dir)
        self.mirror_dir = Path(mirror_dir)
        self.discrepancies = json.loads(Path(discrepancies_path).read_text(encoding="utf-8"))["discrepancies"]
        self.revision = 0

    # ---------- seeding ----------
    def seed(self) -> int:
        registry = json.loads(self.sources_path.read_text(encoding="utf-8"))
        count = 0
        with self.store.connect() as conn:
            for src in registry["sources"]:
                langs = list(src["approved_url"].keys())
                for lang in langs:
                    unit_id = f"{src['source_key']}:{lang}"
                    if conn.execute("SELECT 1 FROM sources WHERE unit_id = ?", (unit_id,)).fetchone():
                        # An approved allow-list change (spec register → sources.json) takes effect on start-up.
                        conn.execute("UPDATE sources SET approved_url = ?, title = ? WHERE unit_id = ?",
                                     (src["approved_url"][lang], src["title"][lang], unit_id))
                        continue
                    other = [x for x in langs if x != lang]
                    conn.execute(
                        "INSERT INTO sources VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (unit_id, src["source_key"], src.get("ref"), src["title"][lang], src["issuer"][lang],
                         src.get("jurisdiction", "CA"), src["authority_level"], src["doc_type"], lang,
                         src["approved_url"][lang], f"{src['source_key']}:{other[0]}" if other else None),
                    )
                    unit = json.loads((self.passages_dir / unit_file_name(unit_id)).read_text(encoding="utf-8"))
                    self._insert_version(conn, unit_id, unit, ApprovalStatus.APPROVED, approved_by="seed")
                    count += 1
        self.revision += 1
        return count

    def _insert_version(self, conn, unit_id: str, unit: dict, approval: ApprovalStatus,
                        approved_by: str | None = None) -> str:
        row = conn.execute("SELECT COALESCE(MAX(version_no), 0) FROM versions WHERE unit_id = ?", (unit_id,)).fetchone()
        version_no = int(row[0]) + 1
        version_id = f"{unit_id}@{version_no}"
        legal_status = unit.get("legal_status", LegalStatus.IN_FORCE.value)
        LegalStatus(legal_status)
        now = now_iso()
        conn.execute(
            "INSERT INTO versions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (version_id, unit_id, version_no, canonical_hash(unit["passages"]), unit.get("title"), unit.get("edition"),
             unit.get("effective_from"), legal_status, approval.value, approved_by,
             now if approval == ApprovalStatus.APPROVED else None, now),
        )
        seen: dict[str, int] = {}
        for p in unit["passages"]:
            base = f"{version_id}#{_slug(p['locator'])}"
            seen[base] = seen.get(base, 0) + 1
            pid = base if seen[base] == 1 else f"{base}-{seen[base]}"
            conn.execute(
                "INSERT INTO passages VALUES (?,?,?,?,?,?,?,?,?)",
                (pid, version_id, p["locator"], p.get("ref"), p.get("heading"), p["text"], p.get("page"),
                 p["anchor_url"], json.dumps(p.get("flags", []))),
            )
        return version_id

    # ---------- reads ----------
    def passages(self, include_comparison: bool = False) -> list[dict]:
        """Approved passages. Operative = approved + in_force + no not_in_force flag."""
        with self.store.connect() as conn:
            rows = conn.execute(
                """SELECT p.*, v.edition, v.legal_status, v.effective_from, v.title AS version_title,
                          s.unit_id, s.source_key, s.title, s.authority_level, s.doc_type, s.language,
                          s.approved_url
                   FROM passages p JOIN versions v ON v.version_id = p.version_id
                   JOIN sources s ON s.unit_id = v.unit_id
                   WHERE v.approval_status = 'approved'"""
            ).fetchall()
        stale = self.stale_units()
        out = []
        for r in rows:
            d = dict(r)
            d["flags"] = json.loads(d["flags"])
            d["title"] = d.pop("version_title") or d["title"]
            d["operative"] = d["legal_status"] == LegalStatus.IN_FORCE.value and "not_in_force" not in d["flags"]
            d["stale"] = d["unit_id"] in stale
            if d["operative"] or include_comparison:
                out.append(d)
        return out

    def stale_units(self) -> set[str]:
        with self.store.connect() as conn:
            rows = conn.execute(
                """SELECT unit_id, result FROM refresh_log r
                   WHERE id = (SELECT MAX(id) FROM refresh_log WHERE unit_id = r.unit_id)"""
            ).fetchall()
        return {r["unit_id"] for r in rows if r["result"] == RefreshResult.FAILED.value}

    def version(self, version_id: str) -> dict | None:
        with self.store.connect() as conn:
            row = conn.execute("SELECT * FROM versions WHERE version_id = ?", (version_id,)).fetchone()
        return dict(row) if row else None

    def units(self) -> list[dict]:
        out = []
        with self.store.connect() as conn:
            for s in conn.execute("SELECT * FROM sources ORDER BY source_key, language").fetchall():
                unit = dict(s)
                versions = [dict(v) for v in conn.execute(
                    "SELECT version_id, version_no, edition, legal_status, approval_status, approved_by, approved_at, created_at "
                    "FROM versions WHERE unit_id = ? ORDER BY version_no", (s["unit_id"],))]
                unit["current_version"] = next((v for v in versions if v["approval_status"] == "approved"
                                                and v["legal_status"] == "in_force"), None)
                unit["comparison_versions"] = [v for v in versions if v["approval_status"] == "approved"
                                               and v["legal_status"] != "in_force"]
                unit["pending_versions"] = [v for v in versions if v["approval_status"] == "pending"]
                unit["version_history"] = versions
                logs = conn.execute("SELECT ran_at, result, reason FROM refresh_log WHERE unit_id = ? ORDER BY id",
                                    (s["unit_id"],)).fetchall()
                ok = [l for l in logs if l["result"] != "failed"]
                bad = [l for l in logs if l["result"] == "failed"]
                unit["last_success_at"] = ok[-1]["ran_at"] if ok else None
                unit["last_failure_at"] = bad[-1]["ran_at"] if bad else None
                unit["last_failure_reason"] = bad[-1]["reason"] if bad else None
                unit["stale"] = bool(logs) and logs[-1]["result"] == "failed"
                out.append(unit)
        return out

    # ---------- lifecycle ----------
    def refresh(self) -> list[dict]:
        results = []
        with self.store.connect() as conn:
            for s in conn.execute("SELECT unit_id FROM sources ORDER BY unit_id").fetchall():
                unit_id = s["unit_id"]
                result, reason, new_version = self._refresh_unit(conn, unit_id)
                conn.execute("INSERT INTO refresh_log (unit_id, ran_at, result, reason) VALUES (?,?,?,?)",
                             (unit_id, now_iso(), result.value, reason))
                results.append({"unit_id": unit_id, "result": result.value, "reason": reason, "version_id": new_version})
        self.revision += 1
        return results

    def _refresh_unit(self, conn, unit_id: str):
        path = self.mirror_dir / unit_file_name(unit_id)
        if not path.exists():
            return RefreshResult.FAILED, f"Snapshot not found for approved location ({path.name})", None
        try:
            unit = json.loads(path.read_text(encoding="utf-8"))
            if unit.get("unit_id") != unit_id or not unit.get("passages"):
                raise ValueError("unit_id mismatch or no passages")
            if any(not p.get("text", "").strip() for p in unit["passages"]):
                raise ValueError("snapshot contains empty passages")
        except Exception as exc:
            return RefreshResult.FAILED, f"Snapshot could not be read or verified: {exc}", None
        approved = conn.execute("SELECT approved_url FROM sources WHERE unit_id = ?", (unit_id,)).fetchone()["approved_url"]
        location = unit.get("approved_url")
        if location and location != approved:
            # FR-008: a new location is a spec change first (Approved source register), never an automatic switch.
            return (RefreshResult.FAILED,
                    f"Source moved to a location that is not on the approved register: {location} "
                    f"(approved: {approved}). Update the spec register first (FR-008).", None)
        digest = canonical_hash(unit["passages"])
        known = conn.execute(
            "SELECT version_id FROM versions WHERE unit_id = ? AND content_sha256 = ? AND approval_status IN ('approved','pending')",
            (unit_id, digest)).fetchone()
        if known:
            return RefreshResult.UNCHANGED, None, None
        version_id = self._insert_version(conn, unit_id, unit, ApprovalStatus.PENDING)
        return RefreshResult.CHANGED_PENDING, None, version_id

    def approve(self, version_id: str, by: str) -> dict:
        with self.store.connect() as conn:
            v = conn.execute("SELECT * FROM versions WHERE version_id = ?", (version_id,)).fetchone()
            if v is None:
                raise KeyError(version_id)
            if v["approval_status"] != ApprovalStatus.PENDING.value:
                raise ValueError("Version is not pending")
            if v["legal_status"] == LegalStatus.IN_FORCE.value:
                conn.execute(
                    "UPDATE versions SET approval_status = 'retired' WHERE unit_id = ? AND approval_status = 'approved' AND legal_status = 'in_force'",
                    (v["unit_id"],))
            conn.execute("UPDATE versions SET approval_status = 'approved', approved_by = ?, approved_at = ? WHERE version_id = ?",
                         (by, now_iso(), version_id))
        self.revision += 1
        return self.version(version_id)

    def reject(self, version_id: str, by: str) -> dict:
        with self.store.connect() as conn:
            v = conn.execute("SELECT approval_status FROM versions WHERE version_id = ?", (version_id,)).fetchone()
            if v is None:
                raise KeyError(version_id)
            if v["approval_status"] != ApprovalStatus.PENDING.value:
                raise ValueError("Version is not pending")
            conn.execute("UPDATE versions SET approval_status = 'retired', approved_by = ?, approved_at = ? WHERE version_id = ?",
                         (f"rejected by {by}", now_iso(), version_id))
        self.revision += 1
        return self.version(version_id)

    def retire(self, unit_id: str, by: str) -> int:
        with self.store.connect() as conn:
            if not conn.execute("SELECT 1 FROM sources WHERE unit_id = ?", (unit_id,)).fetchone():
                raise KeyError(unit_id)
            cur = conn.execute(
                "UPDATE versions SET approval_status = 'retired', approved_by = COALESCE(approved_by,'') || ' | retired by ' || ? "
                "WHERE unit_id = ? AND approval_status = 'approved'", (by, unit_id))
        self.revision += 1
        return cur.rowcount

    def snapshot_id(self) -> str:
        with self.store.connect() as conn:
            ids = [r[0] for r in conn.execute("SELECT version_id FROM versions WHERE approval_status = 'approved' ORDER BY version_id")]
        return hashlib.sha256("|".join(ids).encode()).hexdigest()[:12]
