from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import MediaFile, MediaType


async def add_media(
    session: AsyncSession,
    owner_kind: str,
    owner_id: int,
    file_id: str | None = None,
    file_unique_id: str | None = None,
    local_path: str | None = None,
    media_type: MediaType = MediaType.photo,
    order_index: int = 0,
    caption_holder: bool = False,
) -> MediaFile:
    media = MediaFile(
        owner_kind=owner_kind,
        owner_id=owner_id,
        file_id=file_id,
        file_unique_id=file_unique_id,
        local_path=local_path,
        media_type=media_type,
        order_index=order_index,
        caption_holder=caption_holder,
    )
    session.add(media)
    await session.commit()
    await session.refresh(media)
    return media


async def get_media(session: AsyncSession, owner_kind: str, owner_id: int) -> list[MediaFile]:
    res = await session.execute(
        select(MediaFile)
        .where(MediaFile.owner_kind == owner_kind, MediaFile.owner_id == owner_id)
        .order_by(MediaFile.order_index)
    )
    return list(res.scalars().all())
