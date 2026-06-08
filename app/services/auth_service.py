from __future__ import annotations

from app.config import settings
from app.db.base import SessionLocal
from app.models.models import Role
from app.repositories import admins as admins_repo


async def resolve_role(telegram_id: int) -> Role | None:
    """Return the effective role for a user, or None if not authorized."""
    if telegram_id == settings.owner_telegram_id:
        return Role.owner
    async with SessionLocal() as session:
        admin = await admins_repo.get_admin(session, telegram_id)
        if admin is not None:
            return admin.role
    return None


def is_owner(role: Role | None) -> bool:
    return role == Role.owner
