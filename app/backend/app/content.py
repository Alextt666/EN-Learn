"""Import modules/chunks from content.json (exported on the local machine).

Local machine is the source of truth for content; the server only imports on
startup. Sync is additive: existing chunks keep their SRS state, new chunks are
added as due, zh/tip/position/metadata are updated. Nothing is deleted.
"""

import json
import os
from pathlib import Path

from .config import BACKEND_DIR
from .db import db, now_iso


def content_file() -> Path:
    return Path(os.environ.get("CONTENT_FILE", str(BACKEND_DIR / "content.json")))


def sync_content_file() -> bool:
    """Sync from content.json if present and non-empty. Returns True if applied."""
    path = content_file()
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    modules = data.get("modules") or []
    if not modules:
        return False

    now = now_iso()
    with db() as conn:
        has_active = (
            conn.execute("SELECT 1 FROM modules WHERE status = 'active' LIMIT 1").fetchone()
            is not None
        )
        for mod in modules:
            code = str(mod.get("code") or "").strip()
            if not code:
                continue
            row = conn.execute("SELECT id FROM modules WHERE code = ?", (code,)).fetchone()
            meta = (
                str(mod.get("domain") or ""),
                str(mod.get("title") or code),
                str(mod.get("goal") or ""),
                int(mod.get("week_no") or 0),
                str(mod.get("material_title") or ""),
                str(mod.get("material_url") or ""),
                str(mod.get("material_note") or ""),
                str(mod.get("material_text") or ""),
                str(mod.get("material_audio") or ""),
                str(mod.get("speaking_prompt") or ""),
                str(mod.get("writing_prompt") or ""),
                str(mod.get("roleplay_prompt") or ""),
            )
            if row:
                module_id = row["id"]
                conn.execute(
                    """UPDATE modules
                       SET domain=?, title=?, goal=?, week_no=?,
                           material_title=?, material_url=?, material_note=?,
                           material_text=?, material_audio=?,
                           speaking_prompt=?, writing_prompt=?, roleplay_prompt=?
                       WHERE id=?""",
                    (*meta, module_id),
                )
            else:
                status = "planned" if has_active else "active"
                has_active = True
                cur = conn.execute(
                    """INSERT INTO modules(code, domain, title, goal, week_no, status,
                           material_title, material_url, material_note,
                           material_text, material_audio,
                           speaking_prompt, writing_prompt, roleplay_prompt, created_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (code, *meta[:4], status, *meta[4:], now),
                )
                module_id = cur.lastrowid

            existing = {
                r["en"]: r["id"]
                for r in conn.execute(
                    "SELECT id, en FROM chunks WHERE module_id = ?", (module_id,)
                ).fetchall()
            }
            keep: set[str] = set()
            for pos, ch in enumerate(mod.get("chunks") or []):
                en = str(ch.get("en") or "").strip()
                if not en:
                    continue
                zh = str(ch.get("zh") or "").strip()
                tip = str(ch.get("tip") or "").strip()
                audio_file = str(ch.get("audio_file") or "").strip()
                if en in existing:
                    conn.execute(
                        "UPDATE chunks SET zh=?, tip=?, position=?, audio_file=?, archived=0 WHERE id=?",
                        (zh, tip, pos, audio_file, existing[en]),
                    )
                else:
                    c = conn.execute(
                        "INSERT INTO chunks(module_id, position, en, zh, tip, audio_file, created_at) VALUES(?,?,?,?,?,?,?)",
                        (module_id, pos, en, zh, tip, audio_file, now),
                    )
                    conn.execute(
                        "INSERT INTO card_state(chunk_id, due) VALUES(?, ?)", (c.lastrowid, now)
                    )
                keep.add(en)
            # content.json is the source of truth: chunks removed locally get archived
            if keep:
                placeholders = ",".join("?" for _ in keep)
                conn.execute(
                    f"UPDATE chunks SET archived = 1 WHERE module_id = ? AND archived = 0 "
                    f"AND en NOT IN ({placeholders})",
                    (module_id, *keep),
                )
    return True
