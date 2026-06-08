from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import MediaType, Post, PostStatus


async def create_post(
    session: AsyncSession,
    draft_id: int | None,
    author_telegram_id: int,
    final_text: str,
    media_type: MediaType,
    is_important: bool = False,
) -> Post:
    post = Post(
        draft_id=draft_id,
        author_telegram_id=author_telegram_id,
        final_text=final_text,
        media_type=media_type,
        status=PostStatus.approved,
        is_important=is_important,
    )
    session.add(post)
    await session.commit()
    await session.refresh(post)
    return post


async def get_post(session: AsyncSession, post_id: int) -> Post | None:
    res = await session.execute(select(Post).where(Post.id == post_id))
    return res.scalar_one_or_none()


async def list_scheduled_due(session: AsyncSession, now_utc: datetime) -> list[Post]:
    res = await session.execute(
        select(Post)
        .where(
            Post.status == PostStatus.scheduled,
            Post.scheduled_at.is_not(None),
            Post.scheduled_at <= now_utc,
        )
        .order_by(Post.scheduled_at)
    )
    return list(res.scalars().all())


async def scheduled_times(
    session: AsyncSession, exclude_post_id: int | None = None
) -> set[datetime]:
    query = select(Post.scheduled_at).where(
        Post.status == PostStatus.scheduled, Post.scheduled_at.is_not(None)
    )
    if exclude_post_id is not None:
        query = query.where(Post.id != exclude_post_id)
    res = await session.execute(query)
    return set(res.scalars().all())


async def list_calendar(
    session: AsyncSession,
    start_utc: datetime | None,
    end_utc: datetime | None,
    author_id: int | None = None,
) -> list[Post]:
    query = select(Post).where(
        Post.status == PostStatus.scheduled, Post.scheduled_at.is_not(None)
    )
    if start_utc is not None:
        query = query.where(Post.scheduled_at >= start_utc)
    if end_utc is not None:
        query = query.where(Post.scheduled_at < end_utc)
    if author_id is not None:
        query = query.where(Post.author_telegram_id == author_id)
    query = query.order_by(Post.scheduled_at)
    res = await session.execute(query)
    return list(res.scalars().all())
