"""Local content & audio tooling (run on your machine, not on the server).

Usage:
  python -m app.tts_cli init                 # 用 seed 初始化本地库 data/app.db
  python -m app.tts_cli export               # 本地库的模块/语块 → content.json
  python -m app.tts_cli generate [options]   # 生成语块音频到 tts_assets/
  python -m app.tts_cli status               # 语块与音频覆盖情况
  python -m app.tts_cli upload [options]     # 把 tts_assets/ 上传到 TOS（凭证同 magic-cut-v2）
  python -m app.tts_cli kokoro-setup         # 下载 Kokoro-82M 模型文件（约 300MB）

Typical update flow:
  本地改语块/模块 → export → generate → upload → git add content.json && git push
"""

import argparse
import asyncio
import json
import os
import sys
import urllib.request
from pathlib import Path

from . import tts
from .config import BACKEND_DIR, DB_PATH
from .db import db, init_db
from .materials import MATERIAL_SCRIPTS
from .seed import MODULES, fill_material_scripts, seed_if_empty, seed_missing_chunks

KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
MODELS_DIR = BACKEND_DIR / "models"


def content_file() -> Path:
    return Path(os.environ.get("CONTENT_FILE", str(BACKEND_DIR / "content.json")))


def cmd_init(_args) -> int:
    init_db()
    seed_if_empty()
    seed_missing_chunks()
    fill_material_scripts()
    with db() as conn:
        modules = conn.execute("SELECT COUNT(*) AS n FROM modules").fetchone()["n"]
        chunks = conn.execute("SELECT COUNT(*) AS n FROM chunks WHERE archived = 0").fetchone()["n"]
    print(f"本地库已就绪：{DB_PATH}")
    print(f"模块 {modules} 个，语块 {chunks} 条")
    return 0


def cmd_export(_args) -> int:
    with db() as conn:
        mods = conn.execute("SELECT * FROM modules ORDER BY week_no, id").fetchall()
        if not mods:
            print("本地库为空，先运行 python -m app.tts_cli init", file=sys.stderr)
            return 1
        out = []
        for m in mods:
            rows = conn.execute(
                "SELECT en, zh, tip FROM chunks WHERE module_id = ? AND archived = 0 ORDER BY position, id",
                (m["id"],),
            ).fetchall()
            chunks = []
            for r in rows:
                audio = tts.find_audio(r["en"])
                chunks.append(
                    {
                        "en": r["en"],
                        "zh": r["zh"],
                        "tip": r["tip"],
                        "audio_file": audio.name if audio else "",
                    }
                )
            out.append(
                {
                    "code": m["code"],
                    "domain": m["domain"],
                    "title": m["title"],
                    "goal": m["goal"],
                    "week_no": m["week_no"],
                    "material_title": m["material_title"],
                    "material_url": m["material_url"],
                    "material_note": m["material_note"],
                    "material_text": m["material_text"],
                    "material_audio": (
                        tts.find_audio(m["material_text"]).name
                        if m["material_text"] and tts.find_audio(m["material_text"])
                        else ""
                    ),
                    "quiz": json.loads(m["quiz_json"] or "[]"),
                    "speaking_prompt": m["speaking_prompt"],
                    "writing_prompt": m["writing_prompt"],
                    "roleplay_prompt": m["roleplay_prompt"],
                    "chunks": chunks,
                }
            )
    path = content_file()
    path.write_text(
        json.dumps({"modules": out}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    total = sum(len(m["chunks"]) for m in out)
    print(f"已导出 {len(out)} 个模块、{total} 条语块 → {path}")
    return 0


def collect_chunks(module_code: str | None = None) -> list[tuple[str, str]]:
    """Return (module_code, en) pairs from the local DB, or from seed if no DB yet."""
    items: list[tuple[str, str]] = []
    if DB_PATH.is_file():
        with db() as conn:
            rows = conn.execute(
                """SELECT m.code AS code, c.en AS en FROM chunks c
                   JOIN modules m ON m.id = c.module_id
                   WHERE c.archived = 0 ORDER BY m.week_no, c.position, c.id"""
            ).fetchall()
        items = [(r["code"], r["en"]) for r in rows]
    if not items:
        items = [(m["code"], en) for m in MODULES for en, _zh, _tip in m["chunks"]]
    if module_code:
        items = [(code, en) for code, en in items if code == module_code]
    return items


def collect_materials(module_code: str | None = None) -> list[tuple[str, str]]:
    """Return (module_code, material_text) pairs for listening material scripts."""
    items: list[tuple[str, str]] = []
    if DB_PATH.is_file():
        with db() as conn:
            rows = conn.execute(
                "SELECT code, material_text FROM modules WHERE material_text != '' ORDER BY week_no, id"
            ).fetchall()
        items = [(r["code"], r["material_text"]) for r in rows]
    if not items:
        items = [(m["code"], MATERIAL_SCRIPTS.get(m["code"], "")) for m in MODULES]
        items = [(c, t) for c, t in items if t]
    if module_code:
        items = [(c, t) for c, t in items if c == module_code]
    return items


async def _generate_all(items, provider: str, force: bool, concurrency: int) -> tuple[int, int, list[str]]:
    # dedupe by text so identical chunks only synthesize once
    unique: list[str] = []
    seen: set[str] = set()
    for _code, en in items:
        if en not in seen:
            seen.add(en)
            unique.append(en)

    sem = asyncio.Semaphore(max(1, concurrency))
    done = 0
    ok = 0
    skipped = 0
    failures: list[str] = []
    total = len(unique)

    async def one(text: str) -> None:
        nonlocal done, ok, skipped
        async with sem:
            if not force and tts.find_audio(text):
                done += 1
                skipped += 1
                print(f"[{done}/{total}] skip   {text[:60]}")
                return
            try:
                _path, used = await tts.generate_audio(text, provider=provider, force=force)
                done += 1
                ok += 1
                print(f"[{done}/{total}] {used:<6} {text[:60]}")
            except Exception as exc:  # noqa: BLE001 - report and continue
                done += 1
                failures.append(f"{text} :: {exc}")
                print(f"[{done}/{total}] FAIL   {text[:60]} :: {exc}")

    await asyncio.gather(*(one(t) for t in unique))
    return ok, skipped, failures


def cmd_generate(args) -> int:
    items = collect_chunks(args.module) + collect_materials(args.module)
    if not items:
        print("没有找到语块或听力材料（可先运行 python -m app.tts_cli init）", file=sys.stderr)
        return 1
    print(f"文本 {len(items)} 条（语块 + 听力材料），provider={args.provider}，并发 {args.concurrency}，输出 {tts.TTS_DIR}")
    ok, skipped, failures = asyncio.run(
        _generate_all(items, args.provider, args.force, args.concurrency)
    )
    print(f"完成：新生成 {ok}，跳过已存在 {skipped}，失败 {len(failures)}")
    if failures:
        print("失败列表：", file=sys.stderr)
        for line in failures:
            print("  - " + line, file=sys.stderr)
        return 1
    return 0


def cmd_status(_args) -> int:
    items = collect_chunks()
    materials = collect_materials()
    texts = sorted({en for _code, en in items} | {t for _code, t in materials})
    have = [t for t in texts if tts.find_audio(t)]
    missing = [t for t in texts if not tts.find_audio(t)]
    edge = sum(1 for t in have if tts.audio_path(t, "edge").is_file())
    kokoro = len(have) - edge
    print(f"语块 {len(items)} 条 + 听力材料 {len(materials)} 段（去重 {len(texts)} 段文本）")
    print(f"已有音频 {len(have)}（edge {edge}，kokoro {kokoro}），缺少 {len(missing)}")
    print(f"音频目录：{tts.TTS_DIR}")
    if missing:
        print("缺少示例：")
        for t in missing[:10]:
            print("  - " + t[:80])
    return 0


def cmd_upload(args) -> int:
    from . import tos_upload

    return tos_upload.upload_assets(prefix=args.prefix, verify=not args.no_verify, dry_run=args.dry_run)


def cmd_kokoro_setup(_args) -> int:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    print("Kokoro-82M 模型文件约 300MB，下载到", MODELS_DIR)
    for name, url in KOKORO_FILES.items():
        dest = MODELS_DIR / name
        if dest.is_file() and dest.stat().st_size > 0:
            print(f"已存在，跳过：{dest}")
            continue
        print(f"下载 {name} …")

        def hook(blocks: int, block_size: int, total_size: int, _name=name) -> None:
            if total_size > 0:
                pct = min(100, blocks * block_size * 100 // total_size)
                print(f"\r  {_name} {pct}%", end="", flush=True)

        try:
            urllib.request.urlretrieve(url, dest, reporthook=hook)
            print()
        except Exception as exc:  # noqa: BLE001
            print(f"\n下载失败：{exc}")
            print("可手动下载以下文件放到", MODELS_DIR)
            for n, u in KOKORO_FILES.items():
                print(f"  {n}: {u}")
            return 1
    print("完成。若未安装依赖：pip install kokoro-onnx")
    print("然后可运行：python -m app.tts_cli generate --provider kokoro")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.tts_cli", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="用 seed 初始化本地数据库").set_defaults(func=cmd_init)
    sub.add_parser("export", help="导出本地库内容到 content.json").set_defaults(func=cmd_export)

    gen = sub.add_parser("generate", help="为语块生成音频到 tts_assets/")
    gen.add_argument("--provider", choices=["auto", "edge", "kokoro"], default="auto")
    gen.add_argument("--module", help="只生成某个模块，如 G1")
    gen.add_argument("--force", action="store_true", help="忽略已有音频重新生成")
    gen.add_argument("--concurrency", type=int, default=3)
    gen.set_defaults(func=cmd_generate)

    sub.add_parser("status", help="查看音频覆盖情况").set_defaults(func=cmd_status)

    up = sub.add_parser("upload", help="上传 tts_assets/ 到 TOS")
    up.add_argument("--prefix", help="覆盖 TTS_CDN_PREFIX（默认 tos_beijing/magic_cut/client-mixed-shear/audio/20261224en）")
    up.add_argument("--no-verify", action="store_true", help="跳过 CDN 回读 sha256 校验")
    up.add_argument("--dry-run", action="store_true", help="只列出将要上传的对象")
    up.set_defaults(func=cmd_upload)

    sub.add_parser("kokoro-setup", help="下载 Kokoro-82M 模型文件").set_defaults(func=cmd_kokoro_setup)

    args = parser.parse_args(argv)
    init_db()  # apply schema migrations before any command
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
