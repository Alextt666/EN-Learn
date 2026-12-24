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
os.environ["ADMIN_USERNAME"] = "alex"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client, username="alex", password="test-pass", remember=True):
    r = client.post(
        "/api/auth/login",
        json={"username": username, "password": password, "remember": remember},
    )
    assert r.status_code == 200
    return r


def test_auth_required(client):
    r = client.get("/api/today")
    assert r.status_code == 401


def test_login_wrong_password(client):
    assert client.post("/api/auth/login", json={"username": "alex", "password": "nope"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "nobody", "password": "test-pass"}).status_code == 401


def test_full_learning_loop(client):
    _login(client)

    # seeded active module with 11 personalized chunks
    r = client.get("/api/modules/active")
    assert r.status_code == 200
    data = r.json()
    assert data["module"]["code"] == "G1"
    assert len(data["chunks"]) == 11
    assert len(data["module"]["quiz"]) == 3

    # every module in the roadmap has content seeded
    mods = client.get("/api/modules").json()["modules"]
    assert len(mods) == 29
    assert {"D1", "D2", "D3", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "O1", "O2", "O3", "L1", "L2", "L3"} <= {m["code"] for m in mods}
    assert all(m["chunk_count"] >= 9 for m in mods), [(m["code"], m["chunk_count"]) for m in mods]

    # today + steps
    r = client.get("/api/today")
    assert r.json()["due_count"] == 11
    for step in ("listen", "chunks", "shadow", "speak"):
        r = client.post("/api/today/step", json={"step": step})
        assert r.status_code == 200
    assert r.json()["log"]["completed"] == 1
    assert r.json()["streak"] == 1

    # review queue + grade one card
    queue = client.get("/api/review/queue").json()
    assert queue["due"] == 11
    card = queue["cards"][0]
    assert len(card["previews"]) == 4
    r = client.post(f"/api/review/{card['chunk_id']}", json={"grade": 2})
    assert r.status_code == 200
    assert r.json()["state"]["interval_days"] == 1.0
    assert r.json()["remaining"] == 10

    # add + archive a chunk (admin only)
    mod_id = data["module"]["id"]
    r = client.post(
        f"/api/modules/{mod_id}/chunks",
        json={"en": "Let me walk you through it.", "zh": "我来带你过一遍", "tip": "演示"},
    )
    assert r.status_code == 200
    new_id = r.json()["chunk"]["id"]
    assert client.delete(f"/api/chunks/{new_id}").status_code == 200
    assert len(client.get("/api/modules/active").json()["chunks"]) == 11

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

    # advance module (per user)
    r = client.post("/api/modules/next")
    assert r.json()["module"]["code"] == "G2"
    active = client.get("/api/modules/active").json()
    assert active["module"]["code"] == "G2"
    assert len(active["chunks"]) == 10

    # an old DB whose modules were seeded without chunks gets filled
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
    with_blank = chunks[0]
    plain = chunks[1]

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
    plain = chunks[2]  # not generated into the temp TTS_DIR by the previous test
    r = client.get(f"/api/chunks/{plain['id']}/audio", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["location"].startswith(
        "https://mojian-tos.mobgi.com/tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/"
    )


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


def test_remember_login_cookie_and_renewal(client):
    import time

    from app import auth
    from app.db import db

    # remember=True → persistent cookie for 30 days
    r = _login(client, remember=True)
    sc = r.headers["set-cookie"]
    assert "Max-Age=2592000" in sc
    assert "HttpOnly" in sc

    # remember=False → session cookie (no Max-Age)
    r2 = _login(client, remember=False)
    assert "Max-Age" not in r2.headers["set-cookie"]

    with db() as conn:
        uid = conn.execute("SELECT id FROM users WHERE username = 'alex'").fetchone()["id"]
        tok = auth.make_token(conn, uid, remember=True)
    payload = auth.verify_token(tok)
    assert payload is not None
    assert payload["uid"] == uid
    assert payload["remember"] is True
    assert payload["exp"] - payload["iat"] == 30 * 86400

    # an old "remember me" token gets renewed on the next authenticated request
    with db() as conn:
        old = auth.make_token(conn, uid, remember=True, now=time.time() - 2 * 86400)
    client.cookies.clear()
    client.cookies.set(auth.COOKIE_NAME, old)
    r3 = client.get("/api/today")
    assert r3.status_code == 200
    assert auth.COOKIE_NAME + "=" in r3.headers.get("set-cookie", "")
    client.cookies.clear()
    _login(client)  # restore the normal test cookie


def test_user_isolation_and_admin(client):
    _login(client)  # admin alex

    # create bob
    r = client.post("/api/users", json={"username": "bob", "password": "bob123"})
    assert r.status_code == 200
    bob_id = r.json()["user"]["id"]
    assert client.post("/api/users", json={"username": "bob", "password": "x123"}).status_code == 400

    names = [u["username"] for u in client.get("/api/users").json()["users"]]
    assert "alex" in names and "bob" in names

    # bob logs in: own fresh progress
    _login(client, "bob", "bob123")
    me = client.get("/api/auth/me").json()["user"]
    assert me["username"] == "bob" and me["is_admin"] == 0
    # non-admin cannot manage users or edit content
    assert client.get("/api/users").status_code == 403
    assert client.post("/api/users", json={"username": "eve", "password": "eve123"}).status_code == 403

    active = client.get("/api/modules/active").json()
    assert active["module"]["code"] == "G1"
    assert len(active["chunks"]) == 11
    assert client.get("/api/today").json()["streak"] == 0
    assert client.get("/api/progress").json()["stats"]["total_reviews"] == 0

    # bob grades a card: only bob's progress changes
    card = client.get("/api/review/queue").json()["cards"][0]
    assert client.post(f"/api/review/{card['chunk_id']}", json={"grade": 2}).status_code == 200
    assert client.get("/api/progress").json()["stats"]["total_reviews"] == 1
    assert (
        client.post(
            f"/api/modules/{active['module']['id']}/chunks",
            json={"en": "x", "zh": "x", "tip": ""},
        ).status_code
        == 403
    )

    # alex still has exactly 1 review (from the learning-loop test)
    _login(client)
    assert client.get("/api/progress").json()["stats"]["total_reviews"] == 1
    alex_id = client.get("/api/auth/me").json()["user"]["id"]

    # admin resets bob's password; old password stops working
    assert client.patch(f"/api/users/{bob_id}", json={"password": "newpass"}).status_code == 200
    assert client.post("/api/auth/login", json={"username": "bob", "password": "bob123"}).status_code == 401
    _login(client, "bob", "newpass")
    assert client.get("/api/auth/me").json()["user"]["username"] == "bob"

    # admin cannot delete self; can delete bob
    _login(client)
    assert client.delete(f"/api/users/{alex_id}").status_code == 400
    assert client.delete(f"/api/users/{bob_id}").status_code == 200
    assert client.post("/api/auth/login", json={"username": "bob", "password": "newpass"}).status_code == 401
    _login(client)


def test_recordings_older_than_three_days_are_cleaned(client):
    _login(client)
    from datetime import datetime, timedelta

    from app.db import db
    from app.retention import cleanup_old_recordings

    r = client.post(
        "/api/recordings",
        data={"kind": "selftalk"},
        files={"file": ("old.webm", b"old-audio-bytes", "audio/webm")},
    )
    assert r.status_code == 200
    rid = r.json()["recording"]["id"]

    # age it past the 3-day retention window
    old = (datetime.now() - timedelta(days=4)).isoformat(timespec="seconds")
    with db() as conn:
        conn.execute("UPDATE recordings SET created_at = ? WHERE id = ?", (old, rid))

    removed = cleanup_old_recordings()
    assert removed >= 1
    assert client.get(f"/api/recordings/{rid}/audio").status_code == 404
    ids = [x["id"] for x in client.get("/api/recordings").json()["recordings"]]
    assert rid not in ids


def test_switch_active_module(client):
    _login(client)  # alex; active is G2 at this point in the suite
    mods = client.get("/api/modules").json()["modules"]
    d1 = next(m for m in mods if m["code"] == "D1")
    r = client.post(f"/api/modules/{d1['id']}/activate")
    assert r.status_code == 200

    active = client.get("/api/modules/active").json()
    assert active["module"]["code"] == "D1"
    assert len(active["chunks"]) == 10

    status = {m["code"]: m["status"] for m in client.get("/api/modules").json()["modules"]}
    assert status["D1"] == "active"
    assert status["G2"] == "planned"  # previous active goes back to planned
    assert status["G1"] == "done"     # completed modules stay done

    # switching back restores G2 as active
    g2 = next(m for m in mods if m["code"] == "G2")
    assert client.post(f"/api/modules/{g2['id']}/activate").status_code == 200
    assert client.get("/api/modules/active").json()["module"]["code"] == "G2"


def test_reorder_modules(client):
    _login(client)  # active is G2, G1 done, D1 planned at this point
    mods = client.get("/api/modules").json()["modules"]
    original_ids = [m["id"] for m in mods]
    d1 = next(m for m in mods if m["code"] == "D1")
    g2 = next(m for m in mods if m["code"] == "G2")

    # move D1 to the front
    new_order = [d1["id"]] + [i for i in original_ids if i != d1["id"]]
    assert client.post("/api/modules/reorder", json={"module_ids": new_order}).status_code == 200
    ordered = client.get("/api/modules").json()["modules"]
    assert ordered[0]["code"] == "D1"

    # invalid payload (missing a module) is rejected
    assert (
        client.post("/api/modules/reorder", json={"module_ids": original_ids[:-1]}).status_code
        == 400
    )

    # advancing follows the custom order: D1 is now the first planned module
    r = client.post("/api/modules/next")
    assert r.json()["module"]["code"] == "D1"
    assert client.get("/api/modules/active").json()["module"]["code"] == "D1"

    # restore G2 as active and put the default order back
    assert client.post(f"/api/modules/{g2['id']}/activate").status_code == 200
    assert client.post("/api/modules/reorder", json={"module_ids": original_ids}).status_code == 200
    assert [m["id"] for m in client.get("/api/modules").json()["modules"]] == original_ids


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
