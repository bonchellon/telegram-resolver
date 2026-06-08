from __future__ import annotations

from functools import cached_property
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment / .env file.

    Env var names map case-insensitively to the field names below, e.g.
    BOT_TOKEN -> bot_token, OWNER_TELEGRAM_ID -> owner_telegram_id.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    bot_token: str = ""
    openai_api_key: str = ""
    owner_telegram_id: int = 0
    target_channel_id: str = ""
    openai_model: str = "gpt-4o-mini"
    database_url: str = "sqlite+aiosqlite:////app/data/bot.db"
    media_dir: str = "/app/data/media"
    tz: str = "Europe/London"

    @cached_property
    def timezone(self) -> ZoneInfo:
        try:
            return ZoneInfo(self.tz)
        except Exception:
            return ZoneInfo("UTC")


settings = Settings()
