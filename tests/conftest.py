import json
import shutil
from pathlib import Path

import pytest

from marine import create_app
from marine.config import MIRROR_DIR, PASSAGES_DIR, SOURCES_PATH


def baseline_world(tmp_path: Path) -> tuple[Path, Path]:
    """A pristine simulated web plus an allow-list pinned to it, so behaviour tests don't depend on
    local demo state or on later approved-register changes (KTLO)."""
    mirror = tmp_path / "mirror"
    shutil.copytree(MIRROR_DIR, mirror)
    located: dict[str, dict[str, str]] = {}
    for snap in PASSAGES_DIR.glob("*.json"):
        shutil.copy(snap, mirror / snap.name)
        key, lang = snap.stem.rsplit(".", 1)
        located.setdefault(key, {})[lang] = json.loads(snap.read_text(encoding="utf-8"))["approved_url"]
    data = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    for s in data["sources"]:
        s["approved_url"] = located.get(s["source_key"], s["approved_url"])
    sources = tmp_path / "sources.json"
    sources.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return mirror, sources


@pytest.fixture()
def app(tmp_path: Path):
    mirror, sources = baseline_world(tmp_path)
    app = create_app({"TESTING": True, "DEMO_ROLES": True, "DATABASE": str(tmp_path / "test.db"),
                      "MIRROR_DIR": str(mirror), "SOURCES_PATH": str(sources)})
    app.config["TEST_MIRROR"] = mirror
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def svc(app):
    return app.extensions["marine"]


def role(name: str) -> dict:
    return {"X-Demo-Role": name}


@pytest.fixture()
def ask(client):
    def _ask(question: str, language: str | None = None, context: dict | None = None, **filters):
        body = {"question": question}
        if language:
            body["language"] = language
        if context:
            body["context"] = context
        if filters:
            body["filters"] = filters
        resp = client.post("/api/ask", json=body)
        assert resp.status_code == 200, resp.get_data(as_text=True)
        return resp.get_json()
    return _ask
