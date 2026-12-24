"""TTS for chunk audio.

Normal workflow: generate audio **locally** with `python -m app.tts_cli generate`,
commit `tts_assets/` + `content.json` and push; the server only serves the
pre-generated files and never calls a TTS provider itself.

Providers (generation happens locally only):
- edge:   edge-tts (online, natural, default)
- kokoro: Kokoro-82M via kokoro-onnx (fully offline fallback)
"""

import asyncio
import hashlib
import io
import os
import re
import wave
from pathlib import Path

from .config import BACKEND_DIR

TTS_DIR = Path(os.environ.get("TTS_DIR", BACKEND_DIR / "tts_assets"))
TTS_DIR.mkdir(parents=True, exist_ok=True)

# Where pre-generated audio lives on the TOS CDN (server 302-redirects here when
# the file is not present locally). Set TTS_CDN_PREFIX="" to disable CDN.
CDN_ORIGIN = os.environ.get("TTS_CDN_ORIGIN", "https://mojian-tos.mobgi.com/")
CDN_PREFIX = os.environ.get(
    "TTS_CDN_PREFIX", "tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/"
)

TTS_VOICE = os.environ.get("TTS_VOICE", "en-US-AriaNeural")
TTS_RATE = os.environ.get("TTS_RATE", "+0%")

KOKORO_MODEL = Path(os.environ.get("KOKORO_MODEL", BACKEND_DIR / "models" / "kokoro-v1.0.onnx"))
KOKORO_VOICES = Path(os.environ.get("KOKORO_VOICES", BACKEND_DIR / "models" / "voices-v1.0.bin"))
KOKORO_VOICE = os.environ.get("KOKORO_VOICE", "af_heart")
KOKORO_SPEED = os.environ.get("KOKORO_SPEED", "1.0")

PROVIDERS = ("edge", "kokoro")
MIME_BY_SUFFIX = {".mp3": "audio/mpeg", ".wav": "audio/wav"}


class TTSUnavailable(RuntimeError):
    pass


def normalize_text(text: str) -> str:
    """Turn cloze blanks into something a TTS voice can read."""
    text = re.sub(r"_{2,}", "blank", text)
    return " ".join(text.split())


def _key(provider: str, text: str) -> str:
    if provider == "edge":
        raw = f"edge|{TTS_VOICE}|{TTS_RATE}|{text}"
    else:
        raw = f"kokoro|{KOKORO_VOICE}|{KOKORO_SPEED}|{text}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def audio_path(text: str, provider: str) -> Path:
    text = normalize_text(text)
    suffix = ".mp3" if provider == "edge" else ".wav"
    return TTS_DIR / f"{_key(provider, text)}{suffix}"


def find_audio(text: str) -> Path | None:
    """Return an existing pre-generated audio file for text (edge preferred)."""
    for provider in PROVIDERS:
        path = audio_path(text, provider)
        if path.is_file() and path.stat().st_size > 0:
            return path
    return None


def cdn_url_for_file(filename: str, prefix: str | None = None) -> str:
    """Public CDN URL for an object under the TTS prefix."""
    p = (prefix if prefix is not None else CDN_PREFIX).strip("/")
    return f"{CDN_ORIGIN.rstrip('/')}/{p}/{filename}"


def cdn_audio_url(text: str, provider: str = "edge") -> str | None:
    if not CDN_PREFIX:
        return None
    return cdn_url_for_file(audio_path(text, provider).name)


async def synthesize_edge(text: str) -> bytes:
    try:
        import edge_tts
    except ImportError as exc:
        raise TTSUnavailable("未安装 edge-tts（pip install edge-tts）") from exc
    try:
        communicate = edge_tts.Communicate(text, TTS_VOICE, rate=TTS_RATE)
        data = bytearray()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                data.extend(chunk["data"])
    except Exception as exc:
        raise TTSUnavailable(f"edge-tts 生成失败：{exc}") from exc
    if not data:
        raise TTSUnavailable("edge-tts 返回空音频")
    return bytes(data)


_kokoro_instance = None


def _get_kokoro():
    global _kokoro_instance
    if _kokoro_instance is not None:
        return _kokoro_instance
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise TTSUnavailable("未安装 kokoro-onnx（pip install kokoro-onnx，并准备模型文件）") from exc
    if not KOKORO_MODEL.is_file() or not KOKORO_VOICES.is_file():
        raise TTSUnavailable(
            f"缺少 Kokoro 模型文件：{KOKORO_MODEL} / {KOKORO_VOICES}"
            "（可运行 python -m app.tts_cli kokoro-setup 下载）"
        )
    _kokoro_instance = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    return _kokoro_instance


def synthesize_kokoro(text: str) -> bytes:
    """Generate a 16-bit mono WAV with Kokoro-82M (offline, CPU)."""
    kokoro = _get_kokoro()
    try:
        import numpy as np

        samples, sample_rate = kokoro.create(
            text, voice=KOKORO_VOICE, speed=float(KOKORO_SPEED), lang="en-us"
        )
        pcm = (
            np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0) * 32767
        ).astype("<i2").tobytes()
    except Exception as exc:
        raise TTSUnavailable(f"Kokoro 生成失败：{exc}") from exc
    if not pcm:
        raise TTSUnavailable("Kokoro 返回空音频")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(sample_rate))
        w.writeframes(pcm)
    return buf.getvalue()


async def _synth(provider: str, text: str) -> bytes:
    if provider == "edge":
        return await synthesize_edge(text)
    if provider == "kokoro":
        return await asyncio.to_thread(synthesize_kokoro, text)
    raise ValueError(f"unknown provider: {provider}")


async def generate_audio(text: str, provider: str = "auto", force: bool = False) -> tuple[Path, str]:
    """Generate (or reuse) audio for text. Returns (path, used_provider).

    provider: "edge", "kokoro", or "auto" (edge first, Kokoro fallback).
    """
    text = normalize_text(text)
    if not text:
        raise TTSUnavailable("文本为空")
    if not force:
        existing = find_audio(text)
        if existing:
            used = "edge" if existing.suffix == ".mp3" else "kokoro"
            return existing, used
    if provider not in PROVIDERS and provider != "auto":
        raise ValueError(f"unknown provider: {provider}")
    order = PROVIDERS if provider == "auto" else (provider,)
    errors: list[str] = []
    for name in order:
        try:
            data = await _synth(name, text)
        except TTSUnavailable as exc:
            errors.append(str(exc))
            continue
        path = audio_path(text, name)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)
        return path, name
    raise TTSUnavailable("；".join(errors) or "没有可用的 TTS provider")
