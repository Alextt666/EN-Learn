"""User accounts, password hashing and per-user progress initialization."""

import hashlib
import hmac
import os
import secrets

from .config import APP_PASSWORD
from .db import db, now_iso

PBKDF2_ITERATIONS = 200_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iterations, salt_hex, hash_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), hash_hex)
    except Exception:
        return False


def ensure_user_progress(conn, user_id: int, now: str | None = None) -> None:
    """Give a user their own module statuses, order and card states for all chunks."""
    now = now or now_iso()
    existing = {
        r["module_id"]
        for r in conn.execute(
            "SELECT module_id FROM user_modules WHERE user_id = ?", (user_id,)
        ).fetchall()
    }
    max_pos = conn.execute(
        "SELECT COALESCE(MAX(position), 0) AS p FROM user_modules WHERE user_id = ?",
        (user_id,),
    ).fetchone()["p"]
    has_active = (
        conn.execute(
            "SELECT 1 FROM user_modules WHERE user_id = ? AND status = 'active' LIMIT 1",
            (user_id,),
        ).fetchone()
        is not None
    )
    for m in conn.execute("SELECT id FROM modules ORDER BY week_no, id").fetchall():
        if m["id"] in existing:
            continue
        status = "planned"
        if not has_active:
            status = "active"
            has_active = True
        max_pos += 1
        conn.execute(
            "INSERT INTO user_modules(user_id, module_id, status, position) VALUES(?,?,?,?)",
            (user_id, m["id"], status, max_pos),
        )
    conn.execute(
        """INSERT OR IGNORE INTO card_state(user_id, chunk_id, due)
           SELECT ?, c.id, ? FROM chunks c WHERE c.archived = 0""",
        (user_id, now),
    )


def ensure_all_users_progress() -> None:
    with db() as conn:
        now = now_iso()
        for u in conn.execute("SELECT id FROM users").fetchall():
            ensure_user_progress(conn, u["id"], now)


def ensure_admin_user() -> None:
    """First run: create the admin account (default alex / APP_PASSWORD)."""
    with db() as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        if count:
            return
        username = (os.environ.get("ADMIN_USERNAME") or "alex").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD") or APP_PASSWORD
        conn.execute(
            "INSERT INTO users(username, password_hash, is_admin, created_at) VALUES(?,?,1,?)",
            (username, hash_password(password), now_iso()),
        )


def create_user(conn, username: str, password: str, is_admin: bool = False) -> dict:
    username = username.strip().lower()
    if not username or len(username) > 32:
        raise ValueError("用户名长度需在 1–32 之间")
    if not password or len(password) < 3:
        raise ValueError("密码至少 3 位")
    if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
        raise ValueError("用户名已存在")
    now = now_iso()
    cur = conn.execute(
        "INSERT INTO users(username, password_hash, is_admin, created_at) VALUES(?,?,?,?)",
        (username, hash_password(password), 1 if is_admin else 0, now),
    )
    user_id = cur.lastrowid
    ensure_user_progress(conn, user_id, now)
    return {
        "id": user_id,
        "username": username,
        "is_admin": 1 if is_admin else 0,
        "created_at": now,
    }


def delete_user(conn, user_id: int) -> list[str]:
    """Delete a user and all their progress; returns recording filenames to unlink."""
    files = [
        r["filename"]
        for r in conn.execute(
            "SELECT filename FROM recordings WHERE user_id = ?", (user_id,)
        ).fetchall()
    ]
    for table in (
        "card_state",
        "reviews",
        "daily_logs",
        "recordings",
        "inbox",
        "weekly_results",
        "user_modules",
    ):
        conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    return files
