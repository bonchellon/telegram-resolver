from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User

from app.services.auth_service import resolve_role


class AuthMiddleware(BaseMiddleware):
    """Gate every message/callback: inject the user's role or deny access."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        if user is None:
            return None  # service updates without a user -> ignore

        role = await resolve_role(user.id)
        if role is None:
            if isinstance(event, Message):
                await event.answer("Нет доступа")
            elif isinstance(event, CallbackQuery):
                await event.answer("Нет доступа", show_alert=True)
            return None

        data["role"] = role
        return await handler(event, data)
