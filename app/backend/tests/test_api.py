"""API smoke tests against a temporary data directory."""

import os
import tempfile

import pytest

# Point the app at a throwaway data dir before importing app modules.
_tmp = tempfile.mkdtemp(prefix="speak10-test-")
os.environ["DATA_DIR"] = _tmp
os.environ["APP_PASSWORD"] = "test-pass"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client):
    r = client.post("/api/auth/login", json={"password": "test-pass"})
    assert r.status_code == 200


def test_auth_required(client):
    r = client.get("/api/today")
    assert r.status_code == 401


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"password": "nope"})
    assert r.status_code == 401


def test_full_learning_loop(client):
    _login(client)

    # seeded active module with 9 chunks
    r = client.get("/api/modules/active")
    assert r.status_code == 200
    data = r.json()
    assert data["module"]["code"] == "G1"
    assert len(data["chunks"]) == 9

    # today + steps
    r = client.get("/api/today")
    assert r.json()["due_count"] == 9
    for step in ("listen", "chunks", "shadow", "speak"):
        r = client.post("/api/today/step", json={"step": step})
        assert r.status_code == 200
    assert r.json()["log"]["completed"] == 1
    assert r.json()["streak"] == 1

    # review queue + grade one card
    queue = client.get("/api/review/queue").json()
    assert queue["due"] == 9
    card = queue["cards"][0]
    assert len(card["previews"]) == 4
    r = client.post(f"/api/review/{card['chunk_id']}", json={"grade": 2})
    assert r.status_code == 200
    assert r.json()["state"]["interval_days"] == 1.0
    assert r.json()["remaining"] == 8

    # add + archive a chunk
    mod_id = data["module"]["id"]
    r = client.post(f"/api/modules/{mod_id}/chunks", json={"en": "Let me walk you through it.", "zh": "我来带你过一遍", "tip": "演示"})
    assert r.status_code == 200
    new_id = r.json()["chunk"]["id"]
    assert client.delete(f"/api/chunks/{new_id}").status_code == 200
    assert len(client.get("/api/modules/active").json()["chunks"]) == 9

    # inbox
    r = client.post("/api/inbox", json={"content": "这个方案成本太高"})
    item_id = r.json()["item"]["id"]
    assert client.patch(f"/api/inbox/{item_id}", json={"converted": True}).json()["item"]["converted"] == 1
    assert client.delete(f"/api/inbox/{item_id}").status_code == 200

    # recording upload + fetch
    r = client.post(
        "/api/recordings",
        data={"kind": "weekly", "module_id": str(mod_id), "week_no": "1", "duration_sec": "60"},
        files={"file": ("take.webm", b"fake-audio-bytes", "audio/webm")},
    )
    assert r.status_code == 200
    rec = r.json()["recording"]
    audio = client.get(f"/api/recordings/{rec['id']}/audio")
    assert audio.status_code == 200
    assert audio.content == b"fake-audio-bytes"

    # weekly current
    wk = client.get("/api/weekly/current").json()
    assert len(wk["recall_chunks"]) == 5

    # weekly submit: 18 -> pass
    r = client.post(
        "/api/weekly",
        json={
            "listen_score": 3,
            "speak_fluency": 2,
            "speak_chunks": 2,
            "speak_clarity": 2,
            "speak_completeness": 1,
            "recall_score": 4,
            "use_score": 4,
            "notes": "ok",
            "recording_id": rec["id"],
        },
    )
    assert r.status_code == 200
    res = r.json()["result"]
    assert res["total"] == 18
    assert res["verdict"] == "优秀"
    assert r.json()["next_module"]["code"] == "G2"

    # invalid weekly score rejected
    r = client.post(
        "/api/weekly",
        json={
            "listen_score": 4, "speak_fluency": 0, "speak_chunks": 0,
            "speak_clarity": 0, "speak_completeness": 0, "recall_score": 0, "use_score": 0,
        },
    )
    assert r.status_code == 400

    # advance module
    r = client.post("/api/modules/next")
    assert r.json()["module"]["code"] == "G2"
    assert client.get("/api/modules/active").json()["module"]["code"] == "G2"

    # progress
    p = client.get("/api/progress").json()
    assert p["stats"]["modules_done"] == 1
    assert len(p["results"]) == 1
