"""Retention cleanup: delete recordings older than RECORDING_RETENTION_DAYS."""

from datetime import datetime, timedelta

from .config import RECORDINGS_DIR, RECORDING_RETENTION_DAYS
from .db import db


def cleanup_old_recordings(days: int | None = None) -> int:
    """Remove recordings (DB rows + files) older than `days` (default 3).

    Weekly results that referenced a removed recording keep their scores but
    have recording_id cleared so the UI does not show a broken player.
    """
    days = RECORDING_RETENTION_DAYS if days is None else days
    cutoff = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    with db() as conn:
        rows = conn.execute(
            "SELECT id, filename FROM recordings WHERE created_at < ?", (cutoff,)
        ).fetchall()
        if not rows:
            return 0
        ids = [r["id"] for r in rows]
        placeholders = ",".join("?" for _ in ids)
        conn.execute(
            f"UPDATE weekly_results SET recording_id = NULL WHERE recording_id IN ({placeholders})",
            ids,
        )
        conn.execute("DELETE FROM recordings WHERE created_at < ?", (cutoff,))
    for r in rows:
        try:
            (RECORDINGS_DIR / r["filename"]).unlink(missing_ok=True)
        except OSError:
            pass
    return len(rows)
