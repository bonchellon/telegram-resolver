from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import StyleExample


async def list_examples(session: AsyncSession) -> list[StyleExample]:
    res = await session.execute(select(StyleExample).order_by(StyleExample.created_at))
    return list(res.scalars().all())


async def example_texts(session: AsyncSession) -> list[str]:
    return [e.text for e in await list_examples(session)]


async def add_example(session: AsyncSession, text: str, added_by: int | None) -> StyleExample:
    example = StyleExample(text=text, added_by=added_by)
    session.add(example)
    await session.commit()
    await session.refresh(example)
    return example


async def remove_example(session: AsyncSession, ex_id: int) -> bool:
    res = await session.execute(delete(StyleExample).where(StyleExample.id == ex_id))
    await session.commit()
    return bool(res.rowcount)


async def clear_examples(session: AsyncSession) -> None:
    await session.execute(delete(StyleExample))
    await session.commit()
