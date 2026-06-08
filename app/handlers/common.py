from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.models.models import Role

router = Router(name="common")

HELP_ADMIN = """Я помогаю готовить и планировать посты в канал.

Просто пришлите мне:
• текст;
• пересланный пост из канала;
• фото / видео с подписью;
• документ или гифку;
• альбом из нескольких фото/видео.

Дальше выберите стиль — я предложу 3 варианта, вы отредактируете и поставите пост
в очередь по расписанию или опубликуете сразу.

Команды:
/new — подсказка по созданию поста
/queue — очередь постов
/calendar — календарь публикаций
/style_examples — примеры стиля (только владелец)
/schedule_settings — расписание (только владелец)
/admins — админы (только владелец)
/settings — настройки канала и промпта (только владелец)
/cancel — отменить текущее действие"""

HELP_OWNER_EXTRA = "\n\nВы — владелец: вам доступны все настройки бота."


@router.message(Command("start"))
async def cmd_start(message: Message, role: Role) -> None:
    who = "владелец" if role == Role.owner else "админ"
    text = f"Привет! Доступ есть ({who}).\n\n" + HELP_ADMIN
    if role == Role.owner:
        text += HELP_OWNER_EXTRA
    await message.answer(text)


@router.message(Command("help"))
async def cmd_help(message: Message, role: Role) -> None:
    text = HELP_ADMIN + (HELP_OWNER_EXTRA if role == Role.owner else "")
    await message.answer(text)


@router.message(Command("new"))
async def cmd_new(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Пришлите материал: текст, пересланный пост, фото/видео с подписью или альбом."
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Текущее действие отменено.")
