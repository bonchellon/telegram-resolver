from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import settings as app_settings
from app.db.base import SessionLocal
from app.handlers.states import Flow
from app.keyboards.callbacks import SettingsCB
from app.keyboards.inline import settings_kb
from app.models.models import Role
from app.repositories import settings as settings_repo

router = Router(name="settings")


def _owner_only(role: Role) -> bool:
    return role == Role.owner


@router.message(Command("settings"))
async def cmd_settings(message: Message, role: Role) -> None:
    if not _owner_only(role):
        await message.answer("Настройки доступны только владельцу.")
        return
    async with SessionLocal() as session:
        channel = await settings_repo.get_setting(
            session, "target_channel_id", app_settings.target_channel_id
        )
        prompt = await settings_repo.get_setting(session, "system_prompt_extra", "")
    prompt_preview = (prompt[:200] + "…") if prompt and len(prompt) > 200 else (prompt or "—")
    text = (
        "⚙️ Настройки\n\n"
        f"Канал публикации: {channel or '— (задайте TARGET_CHANNEL_ID)'}\n"
        f"Доп. системный промпт: {prompt_preview}"
    )
    await message.answer(text, reply_markup=settings_kb())


@router.callback_query(SettingsCB.filter())
async def on_settings_action(
    cb: CallbackQuery, callback_data: SettingsCB, state: FSMContext, role: Role
) -> None:
    if not _owner_only(role):
        await cb.answer("Только для владельца", show_alert=True)
        return

    if callback_data.action == "channel":
        await state.set_state(Flow.set_channel)
        await cb.answer()
        await cb.message.answer(
            "Пришлите ID канала (например -1001234567890) или @username канала."
        )
        return

    if callback_data.action == "prompt":
        await state.set_state(Flow.set_prompt)
        await cb.answer()
        await cb.message.answer(
            "Пришлите дополнительный текст системного промпта "
            "(добавится к стилю при генерации). Отправьте «-», чтобы очистить."
        )
        return


@router.message(Flow.set_channel)
async def on_set_channel(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()
    if not value:
        await message.answer("Нужен ID или @username канала.")
        return
    async with SessionLocal() as session:
        await settings_repo.set_setting(session, "target_channel_id", value)
    await state.clear()
    await message.answer(f"Канал публикации обновлён: {value}")


@router.message(Flow.set_prompt)
async def on_set_prompt(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()
    if value == "-":
        value = ""
    async with SessionLocal() as session:
        await settings_repo.set_setting(session, "system_prompt_extra", value)
    await state.clear()
    await message.answer("Системный промпт обновлён." if value else "Доп. промпт очищен.")
