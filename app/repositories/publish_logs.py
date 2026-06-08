from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PublishLog


async def add_log(
    session: AsyncSession, post_id: int, ok: bool, error: str | None = None
) -> None:
    session.add(PublishLog(post_id=post_id, ok=ok, error=error))
    await session.commit()
