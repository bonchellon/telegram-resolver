from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message


class AlbumMiddleware(BaseMiddleware):
    """Collect messages that share a media_group_id into a single album.

    Telegram delivers each item of an album as a separate message. We buffer
    them per media_group_id for a short window and let only the last message
    proceed, passing the full list of messages as ``album`` in handler data.
    """

    def __init__(self, latency: float = 1.0) -> None:
        self.latency = latency
        self._albums: dict[str, list[Message]] = {}

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        if not event.media_group_id:
            return await handler(event, data)

        key = event.media_group_id
        self._albums.setdefault(key, []).append(event)

        # Wait for the rest of the group to arrive.
        await asyncio.sleep(self.latency)

        group = self._albums.get(key)
        if not group:
            return None

        # Only the last message in the group triggers the handler once.
        if group[-1].message_id != event.message_id:
            return None

        album = self._albums.pop(key)
        data["album"] = sorted(album, key=lambda m: m.message_id)
        return await handler(event, data)
