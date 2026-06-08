from __future__ import annotations

import logging
from datetime import datetime

from aiogram import Bot
from aiogram.types import FSInputFile

from app.config import settings
from app.db.base import SessionLocal
from app.models.models import MediaType, Post, PostStatus
from app.repositories import media as media_repo
from app.repositories import posts as posts_repo
from app.repositories import publish_logs as publog_repo
from app.repositories import settings as settings_repo
from app.services.media_service import build_input_media

logger = logging.getLogger(__name__)

CAPTION_LIMIT = 1024
TEXT_LIMIT = 4096


async def resolve_channel(session) -> int | str:
    value = await settings_repo.get_setting(session, "target_channel_id", None)
    value = value or settings.target_channel_id
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def _src(media):
    if media.file_id:
        return media.file_id
    return FSInputFile(media.local_path)


async def _send(bot: Bot, channel: int | str, post: Post, media: list) -> int:
    """Send the post to the channel; return the resulting message id."""
    text = (post.final_text or "").strip()

    # Album / media group
    if post.media_type == MediaType.album and len(media) > 1:
        caption = text if 0 < len(text) <= CAPTION_LIMIT else None
        items = build_input_media(media, caption)
        messages = await bot.send_media_group(channel, items)
        if caption is None and text:
            await bot.send_message(channel, text[:TEXT_LIMIT])
        return messages[0].message_id

    # Single media
    if media:
        item = media[0]
        src = _src(item)
        caption = text if 0 < len(text) <= CAPTION_LIMIT else None
        if item.media_type == MediaType.video:
            message = await bot.send_video(channel, src, caption=caption)
        elif item.media_type == MediaType.document:
            message = await bot.send_document(channel, src, caption=caption)
        elif item.media_type == MediaType.animation:
            message = await bot.send_animation(channel, src, caption=caption)
        else:
            message = await bot.send_photo(channel, src, caption=caption)
        if caption is None and text:
            await bot.send_message(channel, text[:TEXT_LIMIT])
        return message.message_id

    # Text only
    message = await bot.send_message(channel, text[:TEXT_LIMIT] or "(пустой пост)")
    return message.message_id


async def _notify(bot: Bot, chat_id: int, text: str, reply_markup=None) -> None:
    try:
        await bot.send_message(chat_id, text, reply_markup=reply_markup)
    except Exception as exc:  # noqa: BLE001 - notification is best effort
        logger.warning("Failed to notify %s: %s", chat_id, exc)


async def publish_post(bot: Bot, post_id: int) -> tuple[bool, str | None]:
    """Publish a post to the target channel and persist the outcome."""
    from app.keyboards.inline import retry_kb  # local import avoids cycle

    async with SessionLocal() as session:
        post = await posts_repo.get_post(session, post_id)
        if post is None:
            return False, "post not found"
        if post.status == PostStatus.published:
            return True, None

        channel = await resolve_channel(session)
        media = await media_repo.get_media(session, "post", post.id)
        author_id = post.author_telegram_id
        preview = (post.final_text or "(медиа без текста)")[:80]

        try:
            message_id = await _send(bot, channel, post, media)
        except Exception as exc:  # noqa: BLE001 - any send error -> failed status
            post.status = PostStatus.failed
            post.last_error = str(exc)
            await publog_repo.add_log(session, post.id, False, str(exc))
            await session.commit()
            logger.exception("Publish failed for post %s", post_id)
            await _notify(
                bot,
                author_id,
                f"❌ Не удалось опубликовать пост #{post_id}: {exc}",
                reply_markup=retry_kb(post_id),
            )
            if settings.owner_telegram_id and settings.owner_telegram_id != author_id:
                await _notify(
                    bot, settings.owner_telegram_id,
                    f"❌ Ошибка публикации поста #{post_id}: {exc}",
                )
            return False, str(exc)

        post.status = PostStatus.published
        post.published_at = datetime.utcnow()
        post.target_message_id = message_id
        post.last_error = None
        await publog_repo.add_log(session, post.id, True, None)
        await session.commit()

    await _notify(bot, author_id, f"✅ Опубликовано пост #{post_id}:\n{preview}")
    return True, None
