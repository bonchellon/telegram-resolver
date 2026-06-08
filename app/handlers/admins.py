from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, MessageOriginUser

from app.db.base import SessionLocal
from app.handlers.states import Flow
from app.keyboards.callbacks import AdminCB
from app.keyboards.inline import admins_kb
from app.models.models import Role
from app.repositories import admins as admins_repo

router = Router(name="admins")


def _owner_only(role: Role) -> bool:
    return role == Role.owner


@router.message(Command("admins"))
async def cmd_admins(message: Message, role: Role) -> None:
    if not _owner_only(role):
        await message.answer("Управление админами доступно только владельцу.")
        return
    async with SessionLocal() as session:
        admins = await admins_repo.list_admins(session)
    if admins:
        lines = "\n".join(
            f"• {a.username or a.telegram_id} (id {a.telegram_id})" for a in admins
        )
    else:
        lines = "Дополнительных админов пока нет."
    await message.answer(f"Админы:\n{lines}", reply_markup=admins_kb(admins))


@router.callback_query(AdminCB.filter())
async def on_admin_action(
    cb: CallbackQuery, callback_data: AdminCB, state: FSMContext, role: Role
) -> None:
    if not _owner_only(role):
        await cb.answer("Только для владельца", show_alert=True)
        return

    if callback_data.action == "add":
        await state.set_state(Flow.add_admin)
        await cb.answer()
        await cb.message.answer(
            "Пришлите числовой Telegram ID нового админа "
            "или перешлите любое его сообщение."
        )
        return

    if callback_data.action == "remove":
        async with SessionLocal() as session:
            removed = await admins_repo.remove_admin(session, callback_data.telegram_id)
        await cb.answer("Удалён" if removed else "Не найден")
        await cb.message.answer(
            f"Админ {callback_data.telegram_id} удалён."
            if removed
            else "Такого админа нет."
        )


@router.message(Flow.add_admin)
async def on_add_admin(message: Message, state: FSMContext) -> None:
    telegram_id: int | None = None
    username: str | None = None

    origin = message.forward_origin
    if isinstance(origin, MessageOriginUser):
        telegram_id = origin.sender_user.id
        username = origin.sender_user.username or origin.sender_user.full_name
    elif message.text and message.text.strip().lstrip("-").isdigit():
        telegram_id = int(message.text.strip())

    if telegram_id is None:
        await message.answer(
            "Не понял. Пришлите числовой ID или перешлите сообщение пользователя "
            "(у него должна быть открыта пересылка)."
        )
        return

    async with SessionLocal() as session:
        await admins_repo.add_admin(
            session, telegram_id, username, added_by=message.from_user.id
        )
    await state.clear()
    await message.answer(f"Админ добавлен: {username or telegram_id} (id {telegram_id}).")
