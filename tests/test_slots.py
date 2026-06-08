from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.scheduler_service import compute_next_free_slot

TZ = ZoneInfo("Europe/London")
UTC = ZoneInfo("UTC")


def _to_utc(y, mo, d, h, mi):
    return datetime(y, mo, d, h, mi, tzinfo=TZ).astimezone(UTC).replace(tzinfo=None)


def test_returns_none_without_slots():
    now = datetime(2026, 6, 8, 9, 0, tzinfo=TZ)  # Monday
    assert compute_next_free_slot([], set(), now, TZ) is None


def test_picks_next_future_slot_today():
    now = datetime(2026, 6, 8, 9, 0, tzinfo=TZ)  # Monday 09:00
    slots = [(0, 11, 0), (0, 15, 0)]  # Monday 11:00 and 15:00
    result = compute_next_free_slot(slots, set(), now, TZ)
    assert result == _to_utc(2026, 6, 8, 11, 0)


def test_skips_past_times():
    now = datetime(2026, 6, 8, 12, 0, tzinfo=TZ)  # Monday 12:00
    slots = [(0, 11, 0), (0, 15, 0)]
    result = compute_next_free_slot(slots, set(), now, TZ)
    assert result == _to_utc(2026, 6, 8, 15, 0)


def test_skips_taken_slot():
    now = datetime(2026, 6, 8, 9, 0, tzinfo=TZ)
    slots = [(0, 11, 0), (0, 15, 0)]
    taken = {_to_utc(2026, 6, 8, 11, 0)}
    result = compute_next_free_slot(slots, taken, now, TZ)
    assert result == _to_utc(2026, 6, 8, 15, 0)


def test_wraps_to_next_matching_day():
    now = datetime(2026, 6, 8, 20, 0, tzinfo=TZ)  # Monday evening, all done
    slots = [(0, 11, 0)]  # only Mondays
    result = compute_next_free_slot(slots, set(), now, TZ)
    # next Monday
    assert result == _to_utc(2026, 6, 15, 11, 0)
