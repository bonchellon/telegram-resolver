from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ScheduleSlot


async def list_slots(session: AsyncSession) -> list[ScheduleSlot]:
    res = await session.execute(
        select(ScheduleSlot).order_by(
            ScheduleSlot.day_of_week, ScheduleSlot.hour, ScheduleSlot.minute
        )
    )
    return list(res.scalars().all())


async def add_slot(
    session: AsyncSession, day_of_week: int, hour: int, minute: int
) -> ScheduleSlot | None:
    res = await session.execute(
        select(ScheduleSlot).where(
            ScheduleSlot.day_of_week == day_of_week,
            ScheduleSlot.hour == hour,
            ScheduleSlot.minute == minute,
        )
    )
    if res.scalar_one_or_none():
        return None
    slot = ScheduleSlot(day_of_week=day_of_week, hour=hour, minute=minute)
    session.add(slot)
    await session.commit()
    await session.refresh(slot)
    return slot


async def remove_slot(session: AsyncSession, slot_id: int) -> bool:
    res = await session.execute(delete(ScheduleSlot).where(ScheduleSlot.id == slot_id))
    await session.commit()
    return bool(res.rowcount)


async def clear_slots(session: AsyncSession) -> None:
    await session.execute(delete(ScheduleSlot))
    await session.commit()
