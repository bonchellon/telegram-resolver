from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.db.base import SessionLocal
from app.handlers.states import Flow
from app.keyboards.callbacks import SchedCB
from app.keyboards.inline import schedule_kb
from app.models.models import Role
from app.repositories import schedule as schedule_repo
from app.utils.dt import WEEKDAYS_RU
from app.utils.schedule_parse import parse_slot_input

router = Router(name="schedule_settings")

ADD_HINT = (
    "Пришлите слот(ы) в формате: <дни> <время>\n\n"
    "Примеры:\n"
    "• Mon-Fri 11:00,15:00,19:00\n"
    "• Sat,Sun 13:00,18:00\n"
    "• Пн-Пт 11:00\n\n"
    "Дни: mon..sun или пн..вс, можно диапазоны и перечисление через запятую."
)


def _owner_only(role: Role) -> bool:
    return role == Role.owner


async def _render(session) -> str:
    slots = await schedule_repo.list_slots(session)
    if not slots:
        return "Расписание пусто. Добавьте слоты."
    by_day: dict[int, list[str]] = {}
    for slot in slots:
        by_day.setdefault(slot.day_of_week, []).append(f"{slot.hour:02d}:{slot.minute:02d}")
    lines = [f"{WEEKDAYS_RU[d]}: {', '.join(times)}" for d, times in sorted(by_day.items())]
    return "Текущее расписание:\n" + "\n".join(lines)


@router.message(Command("schedule_settings"))
async def cmd_schedule(message: Message, role: Role) -> None:
    if not _owner_only(role):
        await message.answer("Настройка расписания доступна только владельцу.")
        return
    async with SessionLocal() as session:
        text = await _render(session)
        slots = await schedule_repo.list_slots(session)
    await message.answer(text, reply_markup=schedule_kb(slots))


@router.callback_query(SchedCB.filter())
async def on_sched_action(
    cb: CallbackQuery, callback_data: SchedCB, state: FSMContext, role: Role
) -> None:
    if not _owner_only(role):
        await cb.answer("Только для владельца", show_alert=True)
        return

    if callback_data.action == "add":
        await state.set_state(Flow.add_slot)
        await cb.answer()
        await cb.message.answer(ADD_HINT)
        return

    if callback_data.action == "del":
        async with SessionLocal() as session:
            await schedule_repo.remove_slot(session, callback_data.slot_id)
            text = await _render(session)
            slots = await schedule_repo.list_slots(session)
        await cb.answer("Слот удалён")
        await cb.message.answer(text, reply_markup=schedule_kb(slots))
        return

    if callback_data.action == "clear":
        async with SessionLocal() as session:
            await schedule_repo.clear_slots(session)
        await cb.answer("Очищено")
        await cb.message.answer("Расписание очищено.")
        return


@router.message(Flow.add_slot)
async def on_add_slot(message: Message, state: FSMContext) -> None:
    parsed = parse_slot_input(message.text or "")
    if not parsed:
        await message.answer("Не разобрал. " + ADD_HINT)
        return
    added = 0
    async with SessionLocal() as session:
        for day, hour, minute in parsed:
            slot = await schedule_repo.add_slot(session, day, hour, minute)
            if slot is not None:
                added += 1
        text = await _render(session)
        slots = await schedule_repo.list_slots(session)
    await state.clear()
    await message.answer(f"Добавлено слотов: {added}.\n\n{text}", reply_markup=schedule_kb(slots))
