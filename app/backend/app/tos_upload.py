"""Upload locally generated audio assets to Volcengine TOS.

Credentials follow magic-cut-v2 (apps/desktop/src/cloud-export/credential.ts):
  1) GET  {TOS_CRED_API}/Login/getEncrypt         -> encrypt token
  2) POST {TOS_CRED_API}/Common/getTosCredential  -> bucket / region / STS tmp keys
     header: IgnoreToken: <encrypt>

Objects are uploaded with the official `tos` Python SDK, then read back from the
public CDN and compared by sha256.
"""

import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from . import tts

CRED_API = os.environ.get("TOS_CRED_API", "https://cli1.mobgi.com/MagicClient")
TOS_ENDPOINT = os.environ.get("TOS_ENDPOINT", "tos-cn-beijing.volces.com")
CACHE_IMMUTABLE = "public, max-age=31536000, immutable"


def _api_json(url: str, headers: dict | None = None, method: str = "GET") -> dict:
    req = urllib.request.Request(url, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if payload.get("code") != 0 or not payload.get("data"):
        raise RuntimeError(f"TOS 凭证接口异常：code={payload.get('code')}")
    return payload["data"]


def fetch_tos_credential() -> dict:
    """Fetch a short-lived STS credential from the PHP gateway (never logged)."""
    api = CRED_API.rstrip("/")
    enc = _api_json(f"{api}/Login/getEncrypt")
    token = str(enc.get("encrypt") or "").strip()
    if not token:
        raise RuntimeError("getEncrypt 未返回 encrypt")
    data = _api_json(f"{api}/Common/getTosCredential", headers={"IgnoreToken": token}, method="POST")
    c = data.get("credentials") or {}
    cred = {
        "bucket": data.get("bucket"),
        "region": data.get("region"),
        "access_key_id": c.get("tmpSecretId"),
        "access_key_secret": c.get("tmpSecretKey"),
        "sts_token": c.get("sessionToken"),
        "expired_time": data.get("expiredTime"),
    }
    missing = [k for k, v in cred.items() if k != "expired_time" and not v]
    if missing:
        raise RuntimeError(f"TOS 凭证缺少字段：{', '.join(missing)}")
    return cred


def make_client(cred: dict):
    try:
        import tos
    except ImportError as exc:
        raise RuntimeError("未安装 TOS Python SDK（pip install tos）") from exc
    return tos.TosClientV2(
        cred["access_key_id"],
        cred["access_key_secret"],
        TOS_ENDPOINT,
        cred["region"],
        security_token=cred["sts_token"],
        request_timeout=60,
        max_retry_count=2,
    )


def list_assets() -> list[Path]:
    if not tts.TTS_DIR.is_dir():
        return []
    return sorted(
        p
        for p in tts.TTS_DIR.iterdir()
        if p.is_file() and p.suffix in (".mp3", ".wav") and p.stat().st_size > 0
    )


def _cdn_verify(url: str, expected_sha: str) -> tuple[bool, str]:
    sep = "&" if "?" in url else "?"
    full = f"{url}{sep}verify={int(time.time() * 1000)}"
    req = urllib.request.Request(full, headers={"Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
            status = resp.status
    except Exception as exc:  # noqa: BLE001
        return False, f"CDN 读取失败：{exc}"
    actual = hashlib.sha256(body).hexdigest()
    if status != 200 or actual != expected_sha:
        return False, f"CDN 校验不一致：HTTP {status}, sha256 {actual[:12]} != {expected_sha[:12]}"
    return True, "ok"


def upload_assets(prefix: str | None = None, verify: bool = True, dry_run: bool = False) -> int:
    prefix = (prefix if prefix is not None else tts.CDN_PREFIX).strip("/")
    if not prefix:
        print("未设置上传前缀（TTS_CDN_PREFIX 或 --prefix）", file=sys.stderr)
        return 1
    files = list_assets()
    if not files:
        print("tts_assets/ 为空，先运行 python -m app.tts_cli generate", file=sys.stderr)
        return 1
    print(f"目标前缀：{prefix}/  文件数：{len(files)}")
    if dry_run:
        for p in files:
            print(f"  {prefix}/{p.name}  ({p.stat().st_size} bytes)")
        return 0

    cred = fetch_tos_credential()
    print(f"凭证就绪：bucket={cred['bucket']} region={cred['region']}（STS 临时凭证）")
    client = make_client(cred)
    cdn_base = f"{tts.CDN_ORIGIN.rstrip('/')}/{prefix}"

    uploaded = failed = verify_failed = 0
    for i, path in enumerate(files, 1):
        key = f"{prefix}/{path.name}"
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        content_type = "audio/mpeg" if path.suffix == ".mp3" else "audio/wav"
        try:
            client.put_object(
                cred["bucket"],
                key,
                content=data,
                content_type=content_type,
                cache_control=CACHE_IMMUTABLE,
            )
            uploaded += 1
            print(f"[{i}/{len(files)}] put  {key}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"[{i}/{len(files)}] FAIL {key} :: {exc}")
            continue
        if verify:
            ok, msg = _cdn_verify(f"{cdn_base}/{path.name}", sha)
            if not ok:
                verify_failed += 1
                print(f"         verify: {msg}")

    print(f"完成：上传 {uploaded}，失败 {failed}，CDN 校验失败 {verify_failed}")
    return 0 if failed == 0 and verify_failed == 0 else 1
