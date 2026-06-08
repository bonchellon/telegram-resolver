from __future__ import annotations

import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.base import SessionLocal
from app.repositories import posts as posts_repo
from app.repositories import schedule as schedule_repo
from app.services.publishing_service import publish_post

logger = logging.getLogger(__name__)
UTC = ZoneInfo("UTC")


def compute_next_free_slot(
    slots: list[tuple[int, int, int]],
    taken_utc: set[datetime],
    now_local: datetime,
    tz: ZoneInfo,
    horizon_days: int = 60,
) -> datetime | None:
    """Find the earliest future slot not already taken. Returns naive UTC datetime.

    ``slots`` is a list of (day_of_week, hour, minute). ``taken_utc`` is a set of
    naive UTC datetimes already occupied by scheduled posts.
    """
    if not slots:
        return None

    for offset in range(horizon_days):
        day = (now_local + timedelta(days=offset)).date()
        dow = day.weekday()
        todays = sorted({(h, m) for (d, h, m) in slots if d == dow})
        for hour, minute in todays:
            local_dt = datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz)
            if local_dt <= now_local:
                continue
            naive_utc = local_dt.astimezone(UTC).replace(tzinfo=None)
            if naive_utc in taken_utc:
                continue
            return naive_utc
    return None


async def find_next_free_slot(
    session: AsyncSession, exclude_post_id: int | None = None
) -> datetime | None:
    slots = await schedule_repo.list_slots(session)
    slot_tuples = [(s.day_of_week, s.hour, s.minute) for s in slots]
    taken = await posts_repo.scheduled_times(session, exclude_post_id)
    now_local = datetime.now(settings.timezone)
    return compute_next_free_slot(slot_tuples, taken, now_local, settings.timezone)


class SchedulerService:
    """Background loop that publishes due posts from the SQLite queue."""

    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        self.scheduler = AsyncIOScheduler(timezone=settings.timezone)

    def start(self) -> None:
        self.scheduler.add_job(
            self._tick,
            trigger="interval",
            seconds=30,
            id="publish_tick",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.start()
        logger.info("Scheduler started (publish tick every 30s)")

    def shutdown(self) -> None:
        try:
            self.scheduler.shutdown(wait=False)
        except Exception:  # noqa: BLE001
            pass

    async def _tick(self) -> None:
        async with SessionLocal() as session:
            due = await posts_repo.list_scheduled_due(session, datetime.utcnow())
            post_ids = [p.id for p in due]
        for post_id in post_ids:
            try:
                await publish_post(self.bot, post_id)
            except Exception:  # noqa: BLE001 - keep the loop alive
                logger.exception("Unexpected error publishing post %s", post_id)
