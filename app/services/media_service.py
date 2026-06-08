from __future__ import annotations

import re
from pathlib import Path

from aiogram import Bot
from aiogram.types import (
    FSInputFile,
    InputMediaAnimation,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
)

from app.config import settings
from app.models.models import MediaFile, MediaType

_SAFE = re.compile(r"[^A-Za-z0-9._-]")


def _safe_name(name: str) -> str:
    return _SAFE.sub("_", name)[:120] or "file"


async def download_media(bot: Bot, file_id: str, draft_id: int, name_hint: str) -> str:
    """Download a Telegram file into MEDIA_DIR/<draft_id>/ and return the local path."""
    dest_dir = Path(settings.media_dir) / str(draft_id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / _safe_name(name_hint)
    await bot.download(file_id, destination=dest)
    return str(dest)


def _media_source(media: MediaFile):
    """Prefer file_id (no re-upload); fall back to the local file."""
    if media.file_id:
        return media.file_id
    if media.local_path and Path(media.local_path).exists():
        return FSInputFile(media.local_path)
    return media.file_id  # may be None -> caller handles


def build_input_media(media_files: list[MediaFile], caption: str | None):
    """Build an InputMedia list for send_media_group; caption goes on the first item."""
    items: list = []
    for i, media in enumerate(media_files):
        src = _media_source(media)
        cap = caption if i == 0 else None
        if media.media_type == MediaType.video:
            items.append(InputMediaVideo(media=src, caption=cap))
        elif media.media_type == MediaType.document:
            items.append(InputMediaDocument(media=src, caption=cap))
        elif media.media_type == MediaType.animation:
            items.append(InputMediaAnimation(media=src, caption=cap))
        else:
            items.append(InputMediaPhoto(media=src, caption=cap))
    return items
