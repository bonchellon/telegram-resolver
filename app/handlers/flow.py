from __future__ import annotations

import logging

from aiogram import Bot

from app.db.base import SessionLocal
from app.keyboards.inline import preview_kb, variants_kb
from app.models.models import Draft, MediaType, Post, PostStatus
from app.prompts.styles import DEFAULT_STYLE, style_label
from app.repositories import drafts as drafts_repo
from app.repositories import media as media_repo
from app.repositories import posts as posts_repo
from app.repositories import settings as settings_repo
from app.repositories import style_examples as style_ex_repo
from app.repositories import variants as variants_repo
from app.services import openai_service

logger = logging.getLogger(__name__)

MEDIA_LABELS = {
    MediaType.text: "без медиа",
    MediaType.photo: "фото",
    MediaType.video: "видео",
    MediaType.document: "документ",
    MediaType.animation: "анимация",
    MediaType.album: "альбом",
}


async def run_generation(bot: Bot, chat_id: int, draft_id: int, transform: str | None = None) -> None:
    """Generate variants for a draft and show them with control buttons."""
    async with SessionLocal() as session:
        draft = await drafts_repo.get_draft(session, draft_id)
        if draft is None:
            await bot.send_message(chat_id, "Черновик не найден.")
            return
        examples = await style_ex_repo.example_texts(session)
        extra = await settings_repo.get_setting(session, "system_prompt_extra", None)
        source_text = draft.source_text
        style = draft.chosen_style or DEFAULT_STYLE

    await bot.send_message(chat_id, f"Генерирую варианты (стиль: {style_label(style)})…")

    try:
        variants = await openai_service.generate(source_text, style, examples, extra, transform)
    except Exception as exc:  # noqa: BLE001 - surface API errors to the user
        logger.exception("OpenAI generation failed")
        await bot.send_message(chat_id, f"Ошибка генерации через OpenAI: {exc}")
        return

    if not variants:
        await bot.send_message(chat_id, "Не удалось получить варианты. Нажмите «Перегенерировать».")
        return

    async with SessionLocal() as session:
        await variants_repo.replace_variants(session, draft_id, variants)
        await drafts_repo.set_style(session, draft_id, style)

    for i, (label, text) in enumerate(variants):
        body = text if len(text) <= 3900 else text[:3900] + "…"
        await bot.send_message(chat_id, f"Вариант {i + 1} — {label}:\n\n{body}")
    await bot.send_message(chat_id, "Что делаем с постом?", reply_markup=variants_kb(draft_id))


async def create_post_from_text(
    session, draft: Draft, text: str, is_important: bool = False
) -> Post:
    """Create an approved post from a draft and copy its media."""
    post = await posts_repo.create_post(
        session,
        draft_id=draft.id,
        author_telegram_id=draft.author_telegram_id,
        final_text=text,
        media_type=draft.media_type,
        is_important=is_important,
    )
    media = await media_repo.get_media(session, "draft", draft.id)
    for m in media:
        await media_repo.add_media(
            session,
            owner_kind="post",
            owner_id=post.id,
            file_id=m.file_id,
            file_unique_id=m.file_unique_id,
            local_path=m.local_path,
            media_type=m.media_type,
            order_index=m.order_index,
            caption_holder=m.caption_holder,
        )
    draft.status = PostStatus.approved
    await session.commit()
    return post


async def show_preview(bot: Bot, chat_id: int, post: Post) -> None:
    media_note = MEDIA_LABELS.get(post.media_type, post.media_type.value)
    important = " ⭐️ важное" if post.is_important else ""
    text = (post.final_text or "(без текста)").strip()
    body = text if len(text) <= 3500 else text[:3500] + "…"
    header = f"📄 Превью поста #{post.id} ({media_note}{important})\n\n{body}"
    await bot.send_message(chat_id, header, reply_markup=preview_kb(post.id))
