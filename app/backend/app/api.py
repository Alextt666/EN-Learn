import random
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import srs, tts
from .auth import check_password, clear_session_cookie, require_auth, set_session_cookie
from .config import RECORDINGS_DIR
from .db import db, now_iso, today_str

public = APIRouter()
protected = APIRouter(dependencies=[Depends(require_auth)])

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
RECORDING_KINDS = {"selftalk", "shadow", "weekly"}
EXT_BY_MIME = {
    "audio/webm": ".webm",
    "audio/ogg": ".ogg",
    "audio/mp4": ".m4a",
    "audio/mpeg": ".mp3",
    "audio/wav": ".wav",
}


# ---------------------------------------------------------------- auth ----


class LoginIn(BaseModel):
    password: str
    remember: bool = True


@public.post("/auth/login")
def login(body: LoginIn, response: Response):
    if not check_password(body.password):
        raise HTTPException(status_code=401, detail="密码不正确")
    with db() as conn:
        set_session_cookie(response, conn, remember=body.remember)
    return {"ok": True, "remember": body.remember}


@public.post("/auth/logout")
def logout(response: Response):
    clear_session_cookie(response)
    return {"ok": True}


@protected.get("/auth/me")
def me():
    return {"ok": True}


# ------------------------------------------------------------- helpers ----


def _active_module(conn):
    return conn.execute(
        "SELECT * FROM modules WHERE status = 'active' ORDER BY week_no LIMIT 1"
    ).fetchone()


def _module_chunks(conn, module_id: int):
    rows = conn.execute(
        """SELECT c.id, c.module_id, c.position, c.en, c.zh, c.tip, c.archived,
                  cs.due, cs.interval_days, cs.ease, cs.reps, cs.lapses,
                  cs.last_review, cs.leech
           FROM chunks c JOIN card_state cs ON cs.chunk_id = c.id
           WHERE c.module_id = ? AND c.archived = 0
           ORDER BY c.position, c.id""",
        (module_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def _due_count(conn) -> int:
    row = conn.execute(
        """SELECT COUNT(*) AS n
           FROM card_state cs
           JOIN chunks c ON c.id = cs.chunk_id
           JOIN modules m ON m.id = c.module_id
           WHERE cs.due <= ? AND c.archived = 0 AND cs.leech = 0
             AND m.status IN ('active', 'done')""",
        (now_iso(),),
    ).fetchone()
    return row["n"]


def _streak(conn) -> int:
    rows = conn.execute(
        "SELECT date FROM daily_logs WHERE completed = 1 ORDER BY date DESC LIMIT 400"
    ).fetchall()
    dates = {r["date"] for r in rows}
    if not dates:
        return 0
    today = date.today()
    cur = today if today.isoformat() in dates else today - timedelta(days=1)
    if cur.isoformat() not in dates:
        return 0
    n = 0
    while cur.isoformat() in dates:
        n += 1
        cur -= timedelta(days=1)
    return n


def _next_module(conn):
    row = conn.execute(
        "SELECT id, code, title, week_no FROM modules WHERE status = 'planned' ORDER BY week_no LIMIT 1"
    ).fetchone()
    return dict(row) if row else None


# ------------------------------------------------------------- modules ----


@protected.get("/modules")
def list_modules():
    with db() as conn:
        rows = conn.execute(
            """SELECT m.*,
                 (SELECT COUNT(*) FROM chunks c WHERE c.module_id = m.id AND c.archived = 0) AS chunk_count,
                 (SELECT COUNT(*) FROM chunks c JOIN card_state cs ON cs.chunk_id = c.id
                   WHERE c.module_id = m.id AND c.archived = 0 AND cs.reps > 0) AS learned_count
               FROM modules m ORDER BY m.week_no"""
        ).fetchall()
    return {"modules": [dict(r) for r in rows]}


@protected.get("/modules/active")
def get_active_module():
    with db() as conn:
        mod = _active_module(conn)
        if not mod:
            return {"module": None, "chunks": []}
        return {"module": dict(mod), "chunks": _module_chunks(conn, mod["id"])}


@protected.get("/modules/{module_id}")
def get_module(module_id: int):
    with db() as conn:
        mod = conn.execute("SELECT * FROM modules WHERE id = ?", (module_id,)).fetchone()
        if not mod:
            raise HTTPException(status_code=404, detail="模块不存在")
        return {"module": dict(mod), "chunks": _module_chunks(conn, module_id)}


class ChunkIn(BaseModel):
    en: str = Field(min_length=1, max_length=300)
    zh: str = Field(default="", max_length=300)
    tip: str = Field(default="", max_length=300)


@protected.post("/modules/{module_id}/chunks")
def add_chunk(module_id: int, body: ChunkIn):
    en = body.en.strip()
    if not en:
        raise HTTPException(status_code=400, detail="英文语块不能为空")
    with db() as conn:
        mod = conn.execute("SELECT id FROM modules WHERE id = ?", (module_id,)).fetchone()
        if not mod:
            raise HTTPException(status_code=404, detail="模块不存在")
        pos_row = conn.execute(
            "SELECT COALESCE(MAX(position), -1) + 1 AS pos FROM chunks WHERE module_id = ?",
            (module_id,),
        ).fetchone()
        now = now_iso()
        cur = conn.execute(
            "INSERT INTO chunks(module_id, position, en, zh, tip, created_at) VALUES(?,?,?,?,?,?)",
            (module_id, pos_row["pos"], en, body.zh.strip(), body.tip.strip(), now),
        )
        chunk_id = cur.lastrowid
        conn.execute("INSERT INTO card_state(chunk_id, due) VALUES(?, ?)", (chunk_id, now))
        chunk = conn.execute("SELECT * FROM chunks WHERE id = ?", (chunk_id,)).fetchone()
    return {"chunk": dict(chunk)}


@protected.delete("/chunks/{chunk_id}")
def archive_chunk(chunk_id: int):
    with db() as conn:
        cur = conn.execute("UPDATE chunks SET archived = 1 WHERE id = ?", (chunk_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="语块不存在")
    return {"ok": True}


@protected.get("/chunks/{chunk_id}/audio")
def get_chunk_audio(chunk_id: int):
    """Serve pre-generated audio: local tts_assets first, else 302 to the TOS CDN.

    Never generates audio on the server.
    """
    with db() as conn:
        row = conn.execute(
            "SELECT id, en, audio_file FROM chunks WHERE id = ?", (chunk_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="语块不存在")
    headers = {"Cache-Control": "private, max-age=86400"}

    audio_file = row["audio_file"] or ""
    if audio_file:
        safe_name = Path(audio_file).name
        local = tts.TTS_DIR / safe_name
        if local.is_file() and local.stat().st_size > 0:
            media_type = tts.MIME_BY_SUFFIX.get(local.suffix, "application/octet-stream")
            return FileResponse(local, media_type=media_type, headers=headers)
        if tts.CDN_PREFIX:
            return RedirectResponse(tts.cdn_url_for_file(safe_name), status_code=302, headers=headers)

    # 兼容未带 audio_file 的旧数据：先找本地文件，再按默认 edge 文件名跳 CDN
    path = tts.find_audio(row["en"])
    if path:
        media_type = tts.MIME_BY_SUFFIX.get(path.suffix, "application/octet-stream")
        return FileResponse(path, media_type=media_type, headers=headers)
    if tts.CDN_PREFIX:
        url = tts.cdn_audio_url(row["en"])
        if url:
            return RedirectResponse(url, status_code=302, headers=headers)
    raise HTTPException(status_code=404, detail="该语块还没有生成音频")


@protected.get("/modules/{module_id}/material-audio")
def get_material_audio(module_id: int):
    """Serve the module's listening material audio: local file or 302 to TOS CDN."""
    with db() as conn:
        row = conn.execute(
            "SELECT id, material_text, material_audio FROM modules WHERE id = ?", (module_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="模块不存在")
    headers = {"Cache-Control": "private, max-age=86400"}
    audio_file = row["material_audio"] or ""
    if audio_file:
        safe_name = Path(audio_file).name
        local = tts.TTS_DIR / safe_name
        if local.is_file() and local.stat().st_size > 0:
            media_type = tts.MIME_BY_SUFFIX.get(local.suffix, "application/octet-stream")
            return FileResponse(local, media_type=media_type, headers=headers)
        if tts.CDN_PREFIX:
            return RedirectResponse(tts.cdn_url_for_file(safe_name), status_code=302, headers=headers)
    if row["material_text"] and tts.CDN_PREFIX:
        url = tts.cdn_audio_url(row["material_text"])
        if url:
            return RedirectResponse(url, status_code=302, headers=headers)
    raise HTTPException(status_code=404, detail="该模块还没有听力材料音频")


@protected.post("/modules/next")
def advance_module():
    with db() as conn:
        cur = _active_module(conn)
        if not cur:
            raise HTTPException(status_code=404, detail="当前没有进行中的模块")
        conn.execute("UPDATE modules SET status = 'done' WHERE id = ?", (cur["id"],))
        nxt = _next_module(conn)
        if nxt:
            conn.execute("UPDATE modules SET status = 'active' WHERE id = ?", (nxt["id"],))
        return {"module": nxt}


# -------------------------------------------------------------- review ----


@protected.get("/review/queue")
def review_queue():
    now = now_iso()
    with db() as conn:
        rows = conn.execute(
            """SELECT c.id AS chunk_id, c.en, c.zh, c.tip, c.module_id,
                      m.code AS module_code, m.title AS module_title,
                      cs.due, cs.interval_days, cs.ease, cs.reps, cs.lapses, cs.last_review
               FROM card_state cs
               JOIN chunks c ON c.id = cs.chunk_id
               JOIN modules m ON m.id = c.module_id
               WHERE cs.due <= ? AND c.archived = 0 AND cs.leech = 0
                 AND m.status IN ('active', 'done')
               ORDER BY cs.due ASC LIMIT 60""",
            (now,),
        ).fetchall()
        cards = []
        for r in rows:
            d = dict(r)
            state = {
                "ease": d["ease"],
                "interval_days": d["interval_days"],
                "reps": d["reps"],
                "lapses": d["lapses"],
            }
            d["previews"] = [
                srs.format_interval(srs.schedule(state, g)["interval_days"])
                for g in range(4)
            ]
            cards.append(d)
        due = _due_count(conn)
    return {"cards": cards, "due": due}


class ReviewIn(BaseModel):
    grade: int


@protected.post("/review/{chunk_id}")
def submit_review(chunk_id: int, body: ReviewIn):
    if body.grade not in srs.GRADE_NAMES:
        raise HTTPException(status_code=400, detail="grade 必须是 0..3")
    with db() as conn:
        row = conn.execute(
            """SELECT c.id, c.archived, cs.* FROM chunks c
               JOIN card_state cs ON cs.chunk_id = c.id WHERE c.id = ?""",
            (chunk_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="语块不存在")
        state = {
            "ease": row["ease"],
            "interval_days": row["interval_days"],
            "reps": row["reps"],
            "lapses": row["lapses"],
        }
        new_state = srs.schedule(state, body.grade)
        conn.execute(
            """UPDATE card_state
               SET due = ?, interval_days = ?, ease = ?, reps = ?, lapses = ?,
                   last_review = ?, leech = ?
               WHERE chunk_id = ?""",
            (
                new_state["due"],
                new_state["interval_days"],
                new_state["ease"],
                new_state["reps"],
                new_state["lapses"],
                new_state["last_review"],
                new_state["leech"],
                chunk_id,
            ),
        )
        conn.execute(
            "INSERT INTO reviews(chunk_id, grade, reviewed_at, interval_before, interval_after) VALUES(?,?,?,?,?)",
            (
                chunk_id,
                body.grade,
                new_state["last_review"],
                state["interval_days"],
                new_state["interval_days"],
            ),
        )
        if new_state["leech"]:
            conn.execute("UPDATE chunks SET archived = 1 WHERE id = ?", (chunk_id,))
        remaining = _due_count(conn)
    return {"state": new_state, "leech": bool(new_state["leech"]), "remaining": remaining}


# --------------------------------------------------------------- today ----


@protected.get("/today")
def get_today():
    today = today_str()
    with db() as conn:
        log = conn.execute("SELECT * FROM daily_logs WHERE date = ?", (today,)).fetchone()
        log = dict(log) if log else {
            "date": today, "listen": 0, "chunks": 0, "shadow": 0, "speak": 0, "completed": 0,
        }
        mod = _active_module(conn)
        return {
            "date": today,
            "log": log,
            "module": dict(mod) if mod else None,
            "due_count": _due_count(conn),
            "streak": _streak(conn),
        }


class StepIn(BaseModel):
    step: Literal["listen", "chunks", "shadow", "speak"]


@protected.post("/today/step")
def mark_step(body: StepIn):
    today = today_str()
    now = now_iso()
    with db() as conn:
        conn.execute(
            """INSERT INTO daily_logs(date, listen, chunks, shadow, speak, completed, updated_at)
               VALUES(?, 0, 0, 0, 0, 0, ?)
               ON CONFLICT(date) DO NOTHING""",
            (today, now),
        )
        conn.execute(
            f"UPDATE daily_logs SET {body.step} = 1, updated_at = ? WHERE date = ?",
            (now, today),
        )
        conn.execute(
            """UPDATE daily_logs
               SET completed = CASE WHEN listen = 1 AND chunks = 1 AND shadow = 1 AND speak = 1
                                    THEN 1 ELSE 0 END
               WHERE date = ?""",
            (today,),
        )
        log = conn.execute("SELECT * FROM daily_logs WHERE date = ?", (today,)).fetchone()
        return {"log": dict(log), "streak": _streak(conn)}


# -------------------------------------------------------------- weekly ----


@protected.get("/weekly/current")
def weekly_current():
    with db() as conn:
        mod = _active_module(conn)
        if not mod:
            return {"module": None}
        chunks = _module_chunks(conn, mod["id"])
        if len(chunks) >= 5:
            recall = random.sample(chunks, 5)
        else:
            recall = chunks
        existing = conn.execute(
            "SELECT * FROM weekly_results WHERE week_no = ? AND module_id = ? ORDER BY id DESC LIMIT 1",
            (mod["week_no"], mod["id"]),
        ).fetchone()
        history = conn.execute(
            """SELECT id, week_no, date, total, speak_score, recording_id
               FROM weekly_results WHERE module_id = ? AND recording_id IS NOT NULL
               ORDER BY date DESC, id DESC LIMIT 12""",
            (mod["id"],),
        ).fetchall()
        return {
            "module": dict(mod),
            "week_no": mod["week_no"],
            "recall_chunks": [{"id": c["id"], "en": c["en"], "zh": c["zh"]} for c in recall],
            "existing": dict(existing) if existing else None,
            "speaking_history": [dict(r) for r in history],
            "next_module": _next_module(conn),
        }


class WeeklyIn(BaseModel):
    listen_score: int
    speak_fluency: int
    speak_chunks: int
    speak_clarity: int
    speak_completeness: int
    recall_score: int
    use_score: int
    notes: str = Field(default="", max_length=2000)
    recording_id: int | None = None


@protected.post("/weekly")
def submit_weekly(body: WeeklyIn):
    try:
        calc = srs.compute_weekly(
            body.listen_score,
            body.speak_fluency,
            body.speak_chunks,
            body.speak_clarity,
            body.speak_completeness,
            body.recall_score,
            body.use_score,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    with db() as conn:
        mod = _active_module(conn)
        if not mod:
            raise HTTPException(status_code=404, detail="当前没有进行中的模块")
        if body.recording_id is not None:
            rec = conn.execute(
                "SELECT id FROM recordings WHERE id = ?", (body.recording_id,)
            ).fetchone()
            if not rec:
                raise HTTPException(status_code=400, detail="录音不存在")
        now = now_iso()
        cur = conn.execute(
            """INSERT INTO weekly_results(
                   week_no, module_id, date, listen_score,
                   speak_fluency, speak_chunks, speak_clarity, speak_completeness, speak_score,
                   recall_score, use_score, total, verdict, action, notes, recording_id, created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                mod["week_no"], mod["id"], today_str(), body.listen_score,
                body.speak_fluency, body.speak_chunks, body.speak_clarity, body.speak_completeness,
                calc["speak_score"], body.recall_score, body.use_score, calc["total"],
                calc["verdict"], calc["action"], body.notes.strip(), body.recording_id, now,
            ),
        )
        result = conn.execute(
            "SELECT * FROM weekly_results WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        out = dict(result)
        out["action_text"] = calc["action_text"]
        return {"result": out, "next_module": _next_module(conn)}


@protected.get("/weekly/history")
def weekly_history():
    with db() as conn:
        rows = conn.execute(
            """SELECT wr.*, m.code AS module_code, m.title AS module_title
               FROM weekly_results wr LEFT JOIN modules m ON m.id = wr.module_id
               ORDER BY wr.date DESC, wr.id DESC"""
        ).fetchall()
    return {"results": [dict(r) for r in rows]}


# --------------------------------------------------------- recordings ----


@protected.post("/recordings")
async def upload_recording(
    file: UploadFile = File(...),
    kind: str = Form(...),
    module_id: int | None = Form(None),
    week_no: int | None = Form(None),
    duration_sec: float = Form(0),
):
    if kind not in RECORDING_KINDS:
        raise HTTPException(status_code=400, detail="kind 不合法")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="空文件")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="录音过大（上限 20MB）")
    mime = (file.content_type or "").split(";")[0].strip().lower()
    ext = EXT_BY_MIME.get(mime, ".webm")
    filename = f"{uuid.uuid4().hex}{ext}"
    (RECORDINGS_DIR / filename).write_bytes(data)
    now = now_iso()
    with db() as conn:
        cur = conn.execute(
            """INSERT INTO recordings(kind, module_id, week_no, date, filename, mime, duration_sec, created_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            (kind, module_id, week_no, today_str(), filename, mime, round(duration_sec, 2), now),
        )
        rec = conn.execute("SELECT * FROM recordings WHERE id = ?", (cur.lastrowid,)).fetchone()
    out = dict(rec)
    out["url"] = f"/api/recordings/{out['id']}/audio"
    return {"recording": out}


@protected.get("/recordings")
def list_recordings(kind: str | None = None, module_id: int | None = None, limit: int = 20):
    limit = max(1, min(limit, 100))
    sql = """SELECT r.*, m.code AS module_code, m.title AS module_title
             FROM recordings r LEFT JOIN modules m ON m.id = r.module_id WHERE 1=1"""
    params: list = []
    if kind:
        sql += " AND r.kind = ?"
        params.append(kind)
    if module_id is not None:
        sql += " AND r.module_id = ?"
        params.append(module_id)
    sql += " ORDER BY r.created_at DESC, r.id DESC LIMIT ?"
    params.append(limit)
    with db() as conn:
        rows = conn.execute(sql, params).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["url"] = f"/api/recordings/{d['id']}/audio"
        out.append(d)
    return {"recordings": out}


@protected.get("/recordings/{recording_id}/audio")
def get_recording_audio(recording_id: int):
    with db() as conn:
        rec = conn.execute("SELECT * FROM recordings WHERE id = ?", (recording_id,)).fetchone()
    if not rec:
        raise HTTPException(status_code=404, detail="录音不存在")
    path = RECORDINGS_DIR / rec["filename"]
    if not path.is_file():
        raise HTTPException(status_code=404, detail="录音文件丢失")
    return FileResponse(path, media_type=rec["mime"] or "application/octet-stream")


# --------------------------------------------------------------- inbox ----


class InboxIn(BaseModel):
    content: str = Field(min_length=1, max_length=500)


@protected.get("/inbox")
def list_inbox():
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM inbox ORDER BY converted ASC, created_at DESC, id DESC"
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@protected.post("/inbox")
def add_inbox(body: InboxIn):
    content = body.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="内容不能为空")
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO inbox(content, created_at) VALUES(?, ?)", (content, now_iso())
        )
        row = conn.execute("SELECT * FROM inbox WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"item": dict(row)}


class InboxPatch(BaseModel):
    converted: bool


@protected.patch("/inbox/{item_id}")
def update_inbox(item_id: int, body: InboxPatch):
    with db() as conn:
        cur = conn.execute(
            "UPDATE inbox SET converted = ? WHERE id = ?", (1 if body.converted else 0, item_id)
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="记录不存在")
        row = conn.execute("SELECT * FROM inbox WHERE id = ?", (item_id,)).fetchone()
    return {"item": dict(row)}


@protected.delete("/inbox/{item_id}")
def delete_inbox(item_id: int):
    with db() as conn:
        cur = conn.execute("DELETE FROM inbox WHERE id = ?", (item_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True}


# ------------------------------------------------------------ progress ----


@protected.get("/progress")
def get_progress():
    with db() as conn:
        results = conn.execute(
            """SELECT wr.*, m.code AS module_code, m.title AS module_title
               FROM weekly_results wr LEFT JOIN modules m ON m.id = wr.module_id
               ORDER BY wr.date ASC, wr.id ASC"""
        ).fetchall()
        week_ago = (datetime.now() - timedelta(days=7)).isoformat(timespec="seconds")
        month_ago = (date.today() - timedelta(days=30)).isoformat()
        stats = {
            "streak": _streak(conn),
            "active_cards": conn.execute(
                "SELECT COUNT(*) AS n FROM card_state cs "
                "JOIN chunks c ON c.id = cs.chunk_id "
                "JOIN modules m ON m.id = c.module_id "
                "WHERE c.archived = 0 AND cs.leech = 0 AND m.status IN ('active', 'done')"
            ).fetchone()["n"],
            "due_count": _due_count(conn),
            "total_reviews": conn.execute("SELECT COUNT(*) AS n FROM reviews").fetchone()["n"],
            "reviews_7d": conn.execute(
                "SELECT COUNT(*) AS n FROM reviews WHERE reviewed_at >= ?", (week_ago,)
            ).fetchone()["n"],
            "completed_days_30d": conn.execute(
                "SELECT COUNT(*) AS n FROM daily_logs WHERE completed = 1 AND date >= ?",
                (month_ago,),
            ).fetchone()["n"],
            "recordings_count": conn.execute("SELECT COUNT(*) AS n FROM recordings").fetchone()["n"],
            "modules_done": conn.execute(
                "SELECT COUNT(*) AS n FROM modules WHERE status = 'done'"
            ).fetchone()["n"],
            "inbox_open": conn.execute(
                "SELECT COUNT(*) AS n FROM inbox WHERE converted = 0"
            ).fetchone()["n"],
        }
        active = _active_module(conn)
        stats["active_module"] = (
            {"id": active["id"], "code": active["code"], "title": active["title"], "week_no": active["week_no"]}
            if active else None
        )
    return {"results": [dict(r) for r in results], "stats": stats}
