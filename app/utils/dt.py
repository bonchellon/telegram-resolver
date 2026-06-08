from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import settings

UTC = ZoneInfo("UTC")

WEEKDAYS_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def utc_to_local(dt: datetime) -> datetime:
    """Interpret a naive UTC datetime and convert to the configured local tz."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(settings.timezone)


def fmt_local(dt: datetime | None) -> str:
    if dt is None:
        return "—"
    local = utc_to_local(dt)
    return f"{WEEKDAYS_RU[local.weekday()]} {local.strftime('%d.%m %H:%M')}"


def parse_manual_date(text: str) -> datetime | None:
    """Parse user-entered local date/time into a naive UTC datetime."""
    text = text.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%d.%m.%Y %H:%M", "%d.%m %H:%M"):
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            continue
        if fmt == "%d.%m %H:%M":
            parsed = parsed.replace(year=datetime.now(settings.timezone).year)
        local = parsed.replace(tzinfo=settings.timezone)
        return local.astimezone(UTC).replace(tzinfo=None)
    return None
