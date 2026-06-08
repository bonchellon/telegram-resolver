from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.db.base import SessionLocal
from app.handlers.states import Flow
from app.keyboards.callbacks import StyleExCB
from app.keyboards.inline import style_examples_kb
from app.models.models import Role
from app.repositories import style_examples as style_ex_repo

router = Router(name="style_examples")


def _owner_only(role: Role) -> bool:
    return role == Role.owner


@router.message(Command("style_examples"))
async def cmd_style_examples(message: Message, role: Role) -> None:
    if not _owner_only(role):
        await message.answer("Примеры стиля настраивает только владелец.")
        return
    async with SessionLocal() as session:
        examples = await style_ex_repo.list_examples(session)
    if examples:
        lines = "\n\n".join(
            f"#{e.id}: {(e.text[:120] + '…') if len(e.text) > 120 else e.text}"
            for e in examples
        )
        head = f"Примеры стиля ({len(examples)} шт.):\n\n{lines}"
    else:
        head = "Примеров стиля пока нет. Они добавляются в промпт при генерации."
    await message.answer(head, reply_markup=style_examples_kb(examples))


@router.callback_query(StyleExCB.filter())
async def on_style_ex_action(
    cb: CallbackQuery, callback_data: StyleExCB, state: FSMContext, role: Role
) -> None:
    if not _owner_only(role):
        await cb.answer("Только для владельца", show_alert=True)
        return

    if callback_data.action == "add":
        await state.set_state(Flow.add_example)
        await cb.answer()
        await cb.message.answer("Пришлите текст примера поста (как пишет автор).")
        return

    if callback_data.action == "del":
        async with SessionLocal() as session:
            await style_ex_repo.remove_example(session, callback_data.ex_id)
        await cb.answer("Удалён")
        await cb.message.answer(f"Пример #{callback_data.ex_id} удалён.")
        return

    if callback_data.action == "clear":
        async with SessionLocal() as session:
            await style_ex_repo.clear_examples(session)
        await cb.answer("Очищено")
        await cb.message.answer("Все примеры удалены.")
        return


@router.message(Flow.add_example)
async def on_add_example(message: Message, state: FSMContext) -> None:
    text = message.text or message.caption or ""
    if not text.strip():
        await message.answer("Нужен непустой текст примера.")
        return
    async with SessionLocal() as session:
        await style_ex_repo.add_example(session, text.strip(), added_by=message.from_user.id)
    await state.clear()
    await message.answer("Пример добавлен.")
