from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models.models import Base


def _ensure_sqlite_dir() -> None:
    """Make sure the directory for a file-based SQLite DB exists."""
    url = settings.database_url
    marker = "sqlite+aiosqlite:///"
    if url.startswith(marker):
        path = url[len(marker):]
        # leading slash means absolute path
        db_path = Path("/" + path.lstrip("/")) if path.startswith("/") else Path(path)
        if str(db_path) not in (":memory:", ""):
            db_path.parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_dir()

engine = create_async_engine(settings.database_url, echo=False, future=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    """Create tables and the media directory on startup."""
    os.makedirs(settings.media_dir, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
