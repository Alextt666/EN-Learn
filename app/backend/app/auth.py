import base64
import hashlib
import hmac
import json
import secrets
import time

from fastapi import HTTPException, Request, Response

from .config import APP_PASSWORD, COOKIE_SECURE, SESSION_DAYS, SESSION_RENEW_AFTER_SECONDS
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


def make_token(
    conn, remember: bool = True, days: int = SESSION_DAYS, now: float | None = None
) -> str:
    iat = int(now if now is not None else time.time())
    payload = {"iat": iat, "exp": iat + days * 86400, "remember": bool(remember)}
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    return f"{raw}.{_sign(_secret(conn), raw)}"


def verify_token(token: str) -> dict | None:
    """Return the token payload when the signature is valid and not expired."""
    try:
        raw, sig = token.rsplit(".", 1)
    except ValueError:
        return None
    with db() as conn:
        expected = _sign(_secret(conn), raw)
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        payload = json.loads(base64.urlsafe_b64decode(raw))
    except Exception:
        return None
    if int(payload.get("exp", 0)) <= time.time():
        return None
    return payload


def check_password(password: str) -> bool:
    return hmac.compare_digest(password.encode(), APP_PASSWORD.encode())


def require_auth(request: Request, response: Response) -> None:
    token = request.cookies.get(COOKIE_NAME)
    payload = verify_token(token) if token else None
    if not payload:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    # "记住我" 会话：登录满 1 天后再次访问时自动续期，保持 30 天滚动有效
    if payload.get("remember", True):
        iat = int(payload.get("iat", 0))
        if iat and time.time() - iat > SESSION_RENEW_AFTER_SECONDS:
            with db() as conn:
                set_session_cookie(response, conn, remember=True)


def set_session_cookie(response: Response, conn, remember: bool = True) -> None:
    token = make_token(conn, remember=remember)
    kwargs = dict(httponly=True, samesite="lax", secure=COOKIE_SECURE, path="/")
    if remember:
        # 持久化 cookie：关闭浏览器后仍保留 30 天
        kwargs["max_age"] = SESSION_DAYS * 86400
    response.set_cookie(COOKIE_NAME, token, **kwargs)


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")
