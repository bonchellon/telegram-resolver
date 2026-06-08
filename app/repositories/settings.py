from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Setting


async def get_setting(session: AsyncSession, key: str, default: str | None = None) -> str | None:
    res = await session.execute(select(Setting).where(Setting.key == key))
    setting = res.scalar_one_or_none()
    return setting.value if setting else default


async def set_setting(session: AsyncSession, key: str, value: str) -> None:
    res = await session.execute(select(Setting).where(Setting.key == key))
    setting = res.scalar_one_or_none()
    if setting:
        setting.value = value
    else:
        session.add(Setting(key=key, value=value))
    await session.commit()
