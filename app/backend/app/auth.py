import base64
import hashlib
import hmac
import json
import secrets
import time

from fastapi import HTTPException, Request

from .config import APP_PASSWORD, COOKIE_SECURE, SESSION_DAYS
from .db import db, get_setting, set_setting

COOKIE_NAME = "session"
_SECRET: str | None = None


def _secret(conn) -> str:
    global _SECRET
    if _SECRET:
        return _SECRET
    value = get_setting(conn, "session_secret")
    if not value:
        value = secrets.token_hex(32)
        set_setting(conn, "session_secret", value)
    _SECRET = value
    return value


def _sign(secret: str, raw: str) -> str:
    return hmac.new(secret.encode(), raw.encode(), hashlib.sha256).hexdigest()


def make_token(conn, days: int = SESSION_DAYS) -> str:
    payload = {"exp": int(time.time()) + days * 86400}
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    return f"{raw}.{_sign(_secret(conn), raw)}"


def verify_token(token: str) -> bool:
    try:
        raw, sig = token.rsplit(".", 1)
    except ValueError:
        return False
    with db() as conn:
        expected = _sign(_secret(conn), raw)
    if not hmac.compare_digest(sig, expected):
        return False
    try:
        payload = json.loads(base64.urlsafe_b64decode(raw))
    except Exception:
        return False
    return int(payload.get("exp", 0)) > time.time()


def check_password(password: str) -> bool:
    return hmac.compare_digest(password.encode(), APP_PASSWORD.encode())


def require_auth(request: Request) -> None:
    token = request.cookies.get(COOKIE_NAME)
    if not token or not verify_token(token):
        raise HTTPException(status_code=401, detail="未登录或登录已过期")


def set_session_cookie(response, conn) -> None:
    response.set_cookie(
        COOKIE_NAME,
        make_token(conn),
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
    )


def clear_session_cookie(response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")
