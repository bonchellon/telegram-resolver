from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Draft, MediaType, PostStatus


async def create_draft(
    session: AsyncSession,
    author_telegram_id: int,
    source_text: str = "",
    media_type: MediaType = MediaType.text,
    forward_chat_title: str | None = None,
    forward_msg_link: str | None = None,
) -> Draft:
    draft = Draft(
        author_telegram_id=author_telegram_id,
        source_text=source_text,
        media_type=media_type,
        forward_chat_title=forward_chat_title,
        forward_msg_link=forward_msg_link,
        status=PostStatus.draft,
    )
    session.add(draft)
    await session.commit()
    await session.refresh(draft)
    return draft


async def get_draft(session: AsyncSession, draft_id: int) -> Draft | None:
    res = await session.execute(select(Draft).where(Draft.id == draft_id))
    return res.scalar_one_or_none()


async def set_style(session: AsyncSession, draft_id: int, style: str) -> Draft | None:
    draft = await get_draft(session, draft_id)
    if draft:
        draft.chosen_style = style
        draft.status = PostStatus.generated
        await session.commit()
    return draft


async def set_status(session: AsyncSession, draft_id: int, status: PostStatus) -> Draft | None:
    draft = await get_draft(session, draft_id)
    if draft:
        draft.status = status
        await session.commit()
    return draft
