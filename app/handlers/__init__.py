from __future__ import annotations

from aiogram import Dispatcher

from app.handlers import (
    admins,
    common,
    content,
    generation,
    preview,
    queue,
    schedule_settings,
    settings,
    style_examples,
)


def register_all(dp: Dispatcher) -> None:
    # Order matters: command/state handlers first, content catch-all LAST.
    dp.include_router(common.router)
    dp.include_router(admins.router)
    dp.include_router(schedule_settings.router)
    dp.include_router(style_examples.router)
    dp.include_router(settings.router)
    dp.include_router(queue.router)
    dp.include_router(generation.router)
    dp.include_router(preview.router)
    dp.include_router(content.router)
