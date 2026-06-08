from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from app.bot.middlewares import AuthMiddleware
from app.config import settings
from app.handlers import register_all
from app.utils.albums import AlbumMiddleware

COMMANDS = [
    BotCommand(command="start", description="Запуск и помощь"),
    BotCommand(command="help", description="Справка"),
    BotCommand(command="new", description="Создать пост"),
    BotCommand(command="queue", description="Очередь постов"),
    BotCommand(command="calendar", description="Календарь публикаций"),
    BotCommand(command="schedule_settings", description="Расписание (владелец)"),
    BotCommand(command="style_examples", description="Примеры стиля (владелец)"),
    BotCommand(command="admins", description="Админы (владелец)"),
    BotCommand(command="settings", description="Настройки (владелец)"),
    BotCommand(command="cancel", description="Отменить действие"),
]


def create_bot() -> Bot:
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=None),
    )


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())

    # Auth gate on both messages and callbacks (outer = runs first).
    auth = AuthMiddleware()
    dp.message.outer_middleware(auth)
    dp.callback_query.outer_middleware(auth)

    # Group album messages into a single update.
    dp.message.middleware(AlbumMiddleware())

    register_all(dp)
    return dp


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(COMMANDS)
