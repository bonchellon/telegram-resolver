from __future__ import annotations

from datetime import datetime

from aiogram import Bot, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.db.base import SessionLocal
from app.handlers.flow import run_generation, show_preview
from app.handlers.states import Flow
from app.keyboards.callbacks import PreviewCB
from app.keyboards.inline import schedule_choice_kb
from app.models.models import PostStatus
from app.repositories import posts as posts_repo
from app.services.publishing_service import publish_post
from app.services.scheduler_service import find_next_free_slot
from app.utils.dt import fmt_local, parse_manual_date

router = Router(name="preview")


async def schedule_nearest(bot: Bot, chat_id: int, post_id: int) -> None:
    async with SessionLocal() as session:
        post = await posts_repo.get_post(session, post_id)
        if post is None:
            await bot.send_message(chat_id, "Пост не найден.")
            return
        slot = await find_next_free_slot(session, exclude_post_id=post_id)
        if slot is None:
            await bot.send_message(
                chat_id,
                "Нет свободных слотов. Настройте расписание: /schedule_settings",
            )
            return
        post.scheduled_at = slot
        post.status = PostStatus.scheduled
        await session.commit()
        when = fmt_local(slot)
    await bot.send_message(chat_id, f"📌 Пост #{post_id} запланирован на {when}.")


@router.callback_query(PreviewCB.filter())
async def on_preview(cb: CallbackQuery, callback_data: PreviewCB, bot: Bot, state: FSMContext) -> None:
    post_id = callback_data.post_id
    action = callback_data.action
    chat_id = cb.message.chat.id

    if action in ("queue", "nearest"):
        await cb.answer()
        await schedule_nearest(bot, chat_id, post_id)
        return

    if action == "schedule":
        await cb.answer()
        await cb.message.answer(
            "Когда опубликовать?", reply_markup=schedule_choice_kb(post_id, include_now=False)
        )
        return

    if action == "important":
        async with SessionLocal() as session:
            post = await posts_repo.get_post(session, post_id)
            if post:
                post.is_important = True
                await session.commit()
        await cb.answer("Помечено как важное")
        await cb.message.answer(
            "Важный пост. Что делаем?",
            reply_markup=schedule_choice_kb(post_id, include_now=True),
        )
        return

    if action in ("now", "retry"):
        await cb.answer("Публикую…")
        ok, err = await publish_post(bot, post_id)
        await cb.message.answer("✅ Опубликовано." if ok else f"❌ Ошибка публикации: {err}")
        return

    if action == "manual":
        await state.set_state(Flow.manual_date)
        await state.update_data(post_id=post_id)
        await cb.answer()
        await cb.message.answer(
            "Пришлите дату публикации в формате ГГГГ-ММ-ДД ЧЧ:ММ (например 2026-06-10 15:00)."
        )
        return

    if action == "edit":
        await state.set_state(Flow.manual_edit_post)
        await state.update_data(post_id=post_id)
        await cb.answer()
        await cb.message.answer("Пришлите новый текст поста.")
        return

    if action == "regen":
        async with SessionLocal() as session:
            post = await posts_repo.get_post(session, post_id)
            draft_id = post.draft_id if post else None
        if not draft_id:
            await cb.answer("Нет исходного черновика для перегенерации", show_alert=True)
            return
        await cb.answer("Генерирую…")
        await run_generation(bot, chat_id, draft_id)
        return

    if action == "cancel":
        async with SessionLocal() as session:
            post = await posts_repo.get_post(session, post_id)
            if post:
                post.status = PostStatus.cancelled
                post.scheduled_at = None
                await session.commit()
        await cb.answer("Отменено")
        await cb.message.answer("Пост отменён.")
        return


@router.message(Flow.manual_date)
async def on_manual_date(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    post_id = data.get("post_id")
    when = parse_manual_date(message.text or "")
    if when is None:
        await message.answer("Не разобрал дату. Формат: ГГГГ-ММ-ДД ЧЧ:ММ")
        return
    if when <= datetime.utcnow():
        await message.answer("Это время уже прошло. Укажите будущую дату.")
        return
    async with SessionLocal() as session:
        post = await posts_repo.get_post(session, post_id)
        if not post:
            await state.clear()
            await message.answer("Пост не найден.")
            return
        post.scheduled_at = when
        post.status = PostStatus.scheduled
        await session.commit()
    await state.clear()
    await message.answer(f"📌 Пост #{post_id} запланирован на {fmt_local(when)}.")


@router.message(Flow.manual_edit_post)
async def on_manual_edit_post(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    post_id = data.get("post_id")
    text = message.text or message.caption or ""
    if not text:
        await message.answer("Нужен текст поста.")
        return
    async with SessionLocal() as session:
        post = await posts_repo.get_post(session, post_id)
        if not post:
            await state.clear()
            await message.answer("Пост не найден.")
            return
        post.final_text = text
        await session.commit()
    await state.clear()
    async with SessionLocal() as session:
        post = await posts_repo.get_post(session, post_id)
    await show_preview(bot, message.chat.id, post)
