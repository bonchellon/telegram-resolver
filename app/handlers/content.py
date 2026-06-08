from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message,
    MessageOriginChannel,
    MessageOriginChat,
    MessageOriginHiddenUser,
    MessageOriginUser,
)

from app.db.base import SessionLocal
from app.keyboards.inline import style_kb
from app.models.models import MediaType
from app.repositories import drafts as drafts_repo
from app.repositories import media as media_repo
from app.services import media_service

logger = logging.getLogger(__name__)
router = Router(name="content")


def _extract_forward(message: Message) -> tuple[str | None, str | None]:
    origin = message.forward_origin
    if origin is None:
        return None, None
    if isinstance(origin, MessageOriginChannel):
        chat = origin.chat
        if chat.username:
            link = f"https://t.me/{chat.username}/{origin.message_id}"
        else:
            internal = str(chat.id)
            if internal.startswith("-100"):
                internal = internal[4:]
            link = f"https://t.me/c/{internal}/{origin.message_id}"
        return chat.title or chat.username, link
    if isinstance(origin, MessageOriginChat):
        return origin.sender_chat.title, None
    if isinstance(origin, MessageOriginUser):
        return origin.sender_user.full_name, None
    if isinstance(origin, MessageOriginHiddenUser):
        return origin.sender_user_name, None
    return None, None


def _extract_media(message: Message) -> tuple[MediaType, str, str] | None:
    if message.photo:
        photo = message.photo[-1]
        return MediaType.photo, photo.file_id, photo.file_unique_id
    if message.video:
        return MediaType.video, message.video.file_id, message.video.file_unique_id
    if message.animation:
        return MediaType.animation, message.animation.file_id, message.animation.file_unique_id
    if message.document:
        return MediaType.document, message.document.file_id, message.document.file_unique_id
    return None


@router.message(F.text.startswith("/"))
async def unknown_command(message: Message) -> None:
    await message.answer("Неизвестная команда. Список команд — /help")


@router.message()
async def handle_content(
    message: Message,
    bot: Bot,
    state: FSMContext,
    album: list[Message] | None = None,
) -> None:
    # Ignore anything captured while inside an FSM flow (handled elsewhere).
    if await state.get_state() is not None:
        return

    title, link = _extract_forward(message)
    media_items: list[tuple[MediaType, str, str]] = []
    source_text = ""

    if album:
        for msg in album:
            caption = msg.caption or ""
            if caption and not source_text:
                source_text = caption
            item = _extract_media(msg)
            if item:
                media_items.append(item)
        media_type = (
            MediaType.album
            if len(media_items) > 1
            else (media_items[0][0] if media_items else MediaType.text)
        )
    else:
        source_text = message.text or message.caption or ""
        item = _extract_media(message)
        if item:
            media_items.append(item)
            media_type = item[0]
        else:
            media_type = MediaType.text

    if not source_text and not media_items:
        await message.answer("Пришлите текст, фото, видео или альбом.")
        return

    async with SessionLocal() as session:
        draft = await drafts_repo.create_draft(
            session,
            author_telegram_id=message.from_user.id,
            source_text=source_text,
            media_type=media_type,
            forward_chat_title=title,
            forward_msg_link=link,
        )
        draft_id = draft.id

    for idx, (mtype, file_id, file_unique_id) in enumerate(media_items):
        local_path = None
        try:
            local_path = await media_service.download_media(
                bot, file_id, draft_id, f"{idx}_{file_unique_id or file_id}"
            )
        except Exception:  # noqa: BLE001 - download is best effort; file_id still works
            logger.warning("Failed to download media for draft %s", draft_id)
        async with SessionLocal() as session:
            await media_repo.add_media(
                session,
                owner_kind="draft",
                owner_id=draft_id,
                file_id=file_id,
                file_unique_id=file_unique_id,
                local_path=local_path,
                media_type=mtype,
                order_index=idx,
                caption_holder=(idx == 0),
            )

    source_note = f"\nИсточник: {title}" if title else ""
    await message.answer(
        f"Принял материал (черновик #{draft_id}).{source_note}\n\nВыберите стиль:",
        reply_markup=style_kb(draft_id),
    )
