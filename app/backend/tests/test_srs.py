from datetime import datetime

import pytest

from app import srs


def _state(**kw):
    base = {"ease": 2.5, "interval_days": 0, "reps": 0, "lapses": 0}
    base.update(kw)
    return base


def test_new_card_good_goes_one_day():
    now = datetime(2026, 1, 1, 9, 0, 0)
    out = srs.schedule(_state(), 2, now)
    assert out["interval_days"] == 1.0
    assert out["reps"] == 1
    assert out["due"].startswith("2026-01-02T09:00:00")


def test_new_card_easy_goes_two_days():
    out = srs.schedule(_state(), 3)
    assert out["interval_days"] == 2.0
    assert out["ease"] == pytest.approx(2.65)


def test_again_resets_and_lapses():
    out = srs.schedule(_state(interval_days=5, reps=3, ease=2.5), 0)
    assert out["reps"] == 0
    assert out["lapses"] == 1
    assert out["interval_days"] == pytest.approx(10 / 1440, abs=1e-4)
    assert out["ease"] == pytest.approx(2.3)
    assert out["leech"] == 0


def test_third_lapse_marks_leech():
    out = srs.schedule(_state(interval_days=3, reps=2, lapses=2), 0)
    assert out["leech"] == 1
    assert out["lapses"] == 3


def test_good_grows_by_ease():
    out = srs.schedule(_state(interval_days=4, reps=2, ease=2.5), 2)
    assert out["interval_days"] == 10.0


def test_ease_never_below_floor():
    out = srs.schedule(_state(ease=1.35), 0)
    assert out["ease"] == 1.3


def test_hard_shortens_step():
    out = srs.schedule(_state(interval_days=4, reps=2, ease=2.5), 1)
    assert out["interval_days"] == 4.8
    assert out["ease"] == pytest.approx(2.35)


def test_invalid_grade_raises():
    with pytest.raises(ValueError):
        srs.schedule(_state(), 9)


def test_format_interval():
    assert srs.format_interval(10 / 1440) == "10 分钟"
    assert srs.format_interval(1) == "1 天"
    assert srs.format_interval(45) == "1.5 个月"


def test_weekly_scoring_and_verdicts():
    full = srs.compute_weekly(3, 2, 2, 2, 2, 5, 4)
    assert full["speak_score"] == 8
    assert full["total"] == 20
    assert full["verdict"] == "优秀"
    assert full["action"] == "advance"

    assert srs.weekly_verdict(16) == ("优秀", "advance")
    assert srs.weekly_verdict(15) == ("通过", "advance")
    assert srs.weekly_verdict(14) == ("通过", "advance")
    assert srs.weekly_verdict(13) == ("未通过", "retry")
    assert srs.weekly_verdict(10) == ("未通过", "retry")
    assert srs.weekly_verdict(9) == ("预警", "reset")


def test_weekly_rejects_out_of_range():
    with pytest.raises(ValueError):
        srs.compute_weekly(4, 0, 0, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        srs.compute_weekly(0, 3, 0, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        srs.compute_weekly(0, 0, 0, 0, 0, 6, 0)
    with pytest.raises(ValueError):
        srs.compute_weekly(0, 0, 0, 0, 0, 0, 5)
