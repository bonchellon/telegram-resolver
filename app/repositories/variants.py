from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import GenerationVariant


async def replace_variants(
    session: AsyncSession, draft_id: int, variants: list[tuple[str, str]]
) -> list[GenerationVariant]:
    await session.execute(
        delete(GenerationVariant).where(GenerationVariant.draft_id == draft_id)
    )
    objs: list[GenerationVariant] = []
    for i, (label, text) in enumerate(variants):
        obj = GenerationVariant(draft_id=draft_id, idx=i, label=label, text=text)
        session.add(obj)
        objs.append(obj)
    await session.commit()
    return objs


async def get_variant(
    session: AsyncSession, draft_id: int, idx: int
) -> GenerationVariant | None:
    res = await session.execute(
        select(GenerationVariant).where(
            GenerationVariant.draft_id == draft_id, GenerationVariant.idx == idx
        )
    )
    return res.scalar_one_or_none()


async def get_variants(session: AsyncSession, draft_id: int) -> list[GenerationVariant]:
    res = await session.execute(
        select(GenerationVariant)
        .where(GenerationVariant.draft_id == draft_id)
        .order_by(GenerationVariant.idx)
    )
    return list(res.scalars().all())
