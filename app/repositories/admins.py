from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Admin, Role


async def list_admins(session: AsyncSession) -> list[Admin]:
    res = await session.execute(select(Admin).order_by(Admin.created_at))
    return list(res.scalars().all())


async def get_admin(session: AsyncSession, telegram_id: int) -> Admin | None:
    res = await session.execute(select(Admin).where(Admin.telegram_id == telegram_id))
    return res.scalar_one_or_none()


async def add_admin(
    session: AsyncSession,
    telegram_id: int,
    username: str | None,
    added_by: int | None,
    role: Role = Role.admin,
) -> Admin:
    existing = await get_admin(session, telegram_id)
    if existing:
        if username:
            existing.username = username
        await session.commit()
        return existing
    admin = Admin(telegram_id=telegram_id, username=username, added_by=added_by, role=role)
    session.add(admin)
    await session.commit()
    await session.refresh(admin)
    return admin


async def remove_admin(session: AsyncSession, telegram_id: int) -> bool:
    res = await session.execute(delete(Admin).where(Admin.telegram_id == telegram_id))
    await session.commit()
    return bool(res.rowcount)
