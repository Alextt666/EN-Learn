"""API smoke tests against a temporary data directory."""

import asyncio
import os
import tempfile

import pytest

# Point the app at a throwaway data dir before importing app modules.
_tmp = tempfile.mkdtemp(prefix="speak10-test-")
os.environ["DATA_DIR"] = _tmp
os.environ["TTS_DIR"] = os.path.join(_tmp, "tts")
os.environ["TTS_CDN_PREFIX"] = ""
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

    # every module in the roadmap has content seeded
    mods = client.get("/api/modules").json()["modules"]
    assert len(mods) == 13
    assert all(m["chunk_count"] >= 9 for m in mods), [(m["code"], m["chunk_count"]) for m in mods]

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
    active = client.get("/api/modules/active").json()
    assert active["module"]["code"] == "G2"
    assert len(active["chunks"]) == 10

    # an old DB whose modules were seeded without chunks gets filled on startup
    from app.db import db
    from app.seed import seed_missing_chunks

    with db() as conn:
        conn.execute("DELETE FROM chunks WHERE module_id = ?", (active["module"]["id"],))
    assert len(client.get("/api/modules/active").json()["chunks"]) == 0
    seed_missing_chunks()
    assert len(client.get("/api/modules/active").json()["chunks"]) == 10

    # progress
    p = client.get("/api/progress").json()
    assert p["stats"]["modules_done"] == 1
    assert len(p["results"]) == 1


def test_chunk_audio_serves_pre_generated_file(client, monkeypatch):
    _login(client)
    from app import tts

    async def fake_edge(text: str) -> bytes:
        return b"fake-mp3-bytes"

    monkeypatch.setattr(tts, "synthesize_edge", fake_edge)
    chunks = client.get("/api/modules/active").json()["chunks"]
    with_blank = next(c for c in chunks if "___" in c["en"])
    plain = next(c for c in chunks if "___" not in c["en"])

    path, provider = asyncio.run(tts.generate_audio(with_blank["en"], "edge"))
    assert provider == "edge" and path.suffix == ".mp3"

    r = client.get(f"/api/chunks/{with_blank['id']}/audio")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/mpeg")
    assert r.content == b"fake-mp3-bytes"

    # 未生成的语块返回 404，前端会回退浏览器 TTS（服务端不生成）
    r2 = client.get(f"/api/chunks/{plain['id']}/audio")
    assert r2.status_code == 404


def test_chunk_audio_redirects_to_cdn_when_not_local(client, monkeypatch):
    _login(client)
    from app import tts

    monkeypatch.setattr(tts, "CDN_PREFIX", "tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/")
    chunks = client.get("/api/modules/active").json()["chunks"]
    plain = next(c for c in chunks if "___" not in c["en"])
    r = client.get(f"/api/chunks/{plain['id']}/audio", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["location"].startswith(
        "https://mojian-tos.mobgi.com/tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/"
    )


def test_remember_login_cookie_and_renewal(client):
    import time

    from app import auth
    from app.db import db

    # remember=True → persistent cookie for 30 days
    r = client.post("/api/auth/login", json={"password": "test-pass", "remember": True})
    assert r.status_code == 200
    sc = r.headers["set-cookie"]
    assert "Max-Age=2592000" in sc
    assert "HttpOnly" in sc

    # remember=False → session cookie (no Max-Age)
    r2 = client.post("/api/auth/login", json={"password": "test-pass", "remember": False})
    assert r2.status_code == 200
    assert "Max-Age" not in r2.headers["set-cookie"]

    # token carries iat/exp/remember, exp is 30 days after iat
    with db() as conn:
        tok = auth.make_token(conn, remember=True)
    payload = auth.verify_token(tok)
    assert payload is not None
    assert payload["remember"] is True
    assert payload["exp"] - payload["iat"] == 30 * 86400

    # an old "remember me" token gets renewed on the next authenticated request
    with db() as conn:
        old = auth.make_token(conn, remember=True, now=time.time() - 2 * 86400)
    client.cookies.set(auth.COOKIE_NAME, old)
    r3 = client.get("/api/today")
    assert r3.status_code == 200
    assert auth.COOKIE_NAME + "=" in r3.headers.get("set-cookie", "")
    _login(client)  # restore the normal test cookie


def test_material_audio_redirects_to_cdn(client, monkeypatch):
    _login(client)
    from app import tts

    monkeypatch.setattr(tts, "CDN_PREFIX", "tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/")
    mod = client.get("/api/modules/active").json()["module"]
    assert mod["material_text"], "listening script should be synced"
    r = client.get(f"/api/modules/{mod['id']}/material-audio", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["location"].startswith(
        "https://mojian-tos.mobgi.com/tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/"
    )


def test_generate_audio_falls_back_to_kokoro(monkeypatch):
    from app import tts

    async def edge_down(text: str) -> bytes:
        raise tts.TTSUnavailable("edge down")

    def fake_kokoro(text: str) -> bytes:
        return b"RIFF-fake-wav"

    monkeypatch.setattr(tts, "synthesize_edge", edge_down)
    monkeypatch.setattr(tts, "synthesize_kokoro", fake_kokoro)

    text = "Fallback test sentence ___ ."
    path, provider = asyncio.run(tts.generate_audio(text, "auto"))
    assert provider == "kokoro"
    assert path.suffix == ".wav"
    assert tts.find_audio(text) == path
    assert tts.normalize_text(text) == "Fallback test sentence blank ."
    # 再次生成直接命中缓存
    again, used = asyncio.run(tts.generate_audio(text, "edge"))
    assert used == "kokoro" and again == path
