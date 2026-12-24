"""Spaced repetition + weekly-test scoring rules (pure functions, easy to test)."""

from datetime import datetime, timedelta

GRADE_NAMES = {0: "again", 1: "hard", 2: "good", 3: "easy"}
LEECH_LAPSES = 3
RELEARN_MINUTES = 10


def schedule(state: dict, grade: int, now: datetime | None = None) -> dict:
    """Return the next card state for a review grade (0..3)."""
    if grade not in GRADE_NAMES:
        raise ValueError(f"invalid grade: {grade}")
    now = now or datetime.now()

    ease = float(state.get("ease", 2.5))
    interval = float(state.get("interval_days", 0))
    reps = int(state.get("reps", 0))
    lapses = int(state.get("lapses", 0))

    if grade == 0:  # again
        lapses += 1
        ease = max(1.3, ease - 0.2)
        reps = 0
        interval = RELEARN_MINUTES / 1440
    elif grade == 1:  # hard
        ease = max(1.3, ease - 0.15)
        interval = max(1.0, interval * 1.2) if interval >= 1 else 1.0
        reps += 1
    elif grade == 2:  # good
        if reps == 0 or interval < 1:
            interval = 1.0
        else:
            interval = interval * ease
        reps += 1
    else:  # easy
        if reps == 0:
            interval = 2.0
        else:
            interval = max(1.0, interval * ease * 1.3)
        ease = ease + 0.15
        reps += 1

    interval = round(interval, 3)
    leech = 1 if lapses >= LEECH_LAPSES else 0
    due = now + timedelta(days=interval)
    return {
        "due": due.isoformat(timespec="seconds"),
        "interval_days": interval,
        "ease": round(ease, 3),
        "reps": reps,
        "lapses": lapses,
        "leech": leech,
        "last_review": now.isoformat(timespec="seconds"),
    }


def format_interval(days: float) -> str:
    if days <= 0:
        return "现在"
    minutes = days * 1440
    if minutes < 60:
        return f"{max(1, round(minutes))} 分钟"
    if days < 1:
        return f"{round(minutes / 60)} 小时"
    if days < 30:
        return f"{round(days)} 天"
    months = days / 30
    if months < 12:
        return f"{months:.1f} 个月"
    return f"{days / 365:.1f} 年"


# ---- weekly test ---------------------------------------------------------

WEEKLY_MAX = {"listen": 3, "speak": 8, "recall": 5, "use": 4}
PASS_SCORE = 14
EXCELLENT_SCORE = 16


def weekly_verdict(total: int) -> tuple[str, str]:
    """Return (verdict label, action key)."""
    if total >= EXCELLENT_SCORE:
        return "优秀", "advance"
    if total >= PASS_SCORE:
        return "通过", "advance"
    if total >= 10:
        return "未通过", "retry"
    return "预警", "reset"


def weekly_action_text(action: str) -> str:
    return {
        "advance": "进入下一模块（可启用加量包）",
        "retry": "同主题再练一周，换一段材料，不换模块",
        "reset": "退回上一模块，语块减半，只做保底 2 分钟",
    }[action]


def compute_weekly(
    listen_score: int,
    speak_fluency: int,
    speak_chunks: int,
    speak_clarity: int,
    speak_completeness: int,
    recall_score: int,
    use_score: int,
) -> dict:
    """Validate ranges, sum up, and derive verdict + action."""
    checks = [
        ("listen_score", listen_score, 3),
        ("speak_fluency", speak_fluency, 2),
        ("speak_chunks", speak_chunks, 2),
        ("speak_clarity", speak_clarity, 2),
        ("speak_completeness", speak_completeness, 2),
        ("recall_score", recall_score, 5),
        ("use_score", use_score, 4),
    ]
    for name, value, maximum in checks:
        if not isinstance(value, int) or value < 0 or value > maximum:
            raise ValueError(f"{name} 必须在 0..{maximum} 之间")
    speak_score = speak_fluency + speak_chunks + speak_clarity + speak_completeness
    total = listen_score + speak_score + recall_score + use_score
    verdict, action = weekly_verdict(total)
    return {
        "speak_score": speak_score,
        "total": total,
        "verdict": verdict,
        "action": action,
        "action_text": weekly_action_text(action),
    }
