import shutil
from pathlib import Path

import pytest

from marine import create_app
from marine.config import MIRROR_DIR


@pytest.fixture()
def app(tmp_path: Path):
    mirror = tmp_path / "mirror"
    shutil.copytree(MIRROR_DIR, mirror)
    app = create_app({"TESTING": True, "DEMO_ROLES": True, "DATABASE": str(tmp_path / "test.db"),
                      "MIRROR_DIR": str(mirror)})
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
