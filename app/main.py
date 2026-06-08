from __future__ import annotations

import asyncio
import logging

from app.bot import create_bot, create_dispatcher, set_commands
from app.config import settings
from app.db.base import init_db
from app.services.scheduler_service import SchedulerService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is not set. Fill in your .env file.")

    await init_db()

    bot = create_bot()
    dp = create_dispatcher()

    scheduler = SchedulerService(bot)
    scheduler.start()

    try:
        await set_commands(bot)
    except Exception:  # noqa: BLE001 - setting commands must not block startup
        logger.warning("Could not set bot commands", exc_info=True)

    logger.info("Bot started. Owner id=%s, channel=%s", settings.owner_telegram_id, settings.target_channel_id)
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
