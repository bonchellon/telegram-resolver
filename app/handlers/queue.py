from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import settings
from app.db.base import SessionLocal
from app.handlers.flow import show_preview
from app.handlers.preview import schedule_nearest
from app.handlers.states import Flow
from app.keyboards.callbacks import QueueCB, QueueFilterCB
from app.keyboards.inline import post_line, queue_filter_kb, queue_item_kb
from app.models.models import PostStatus, Role
from app.repositories import posts as posts_repo
from app.services.publishing_service import publish_post

router = Router(name="queue")
UTC = ZoneInfo("UTC")


def _to_utc(local_dt: datetime) -> datetime:
    return local_dt.astimezone(UTC).replace(tzinfo=None)


def _range_utc(scope: str) -> tuple[datetime | None, datetime | None]:
    tz = settings.timezone
    now_local = datetime.now(tz)
    midnight = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    if scope == "today":
        return _to_utc(midnight), _to_utc(midnight + timedelta(days=1))
    if scope == "tomorrow":
        return _to_utc(midnight + timedelta(days=1)), _to_utc(midnight + timedelta(days=2))
    if scope == "week":
        return _to_utc(now_local), _to_utc(now_local + timedelta(days=7))
    return None, None  # all


@router.message(Command("queue"))
@router.message(Command("calendar"))
async def cmd_queue(message: Message) -> None:
    await message.answer("Какой период показать?", reply_markup=queue_filter_kb())


@router.callback_query(QueueFilterCB.filter())
async def on_filter(cb: CallbackQuery, callback_data: QueueFilterCB, role: Role) -> None:
    start, end = _range_utc(callback_data.scope)
    author_id = None if role == Role.owner else cb.from_user.id
    async with SessionLocal() as session:
        posts = await posts_repo.list_calendar(session, start, end, author_id)
    await cb.answer()
    if not posts:
        await cb.message.answer("Запланированных постов в этом периоде нет.")
        return
    await cb.message.answer(f"Найдено постов: {len(posts)}")
    for post in posts:
        await cb.message.answer(post_line(post), reply_markup=queue_item_kb(post.id))


@router.callback_query(QueueCB.filter())
async def on_queue_action(
    cb: CallbackQuery, callback_data: QueueCB, bot: Bot, state: FSMContext, role: Role
) -> None:
    post_id = callback_data.post_id
    action = callback_data.action

    async with SessionLocal() as session:
        post = await posts_repo.get_post(session, post_id)
        if post is None:
            await cb.answer("Пост не найден", show_alert=True)
            return
        if role != Role.owner and post.author_telegram_id != cb.from_user.id:
            await cb.answer("Это не ваш пост", show_alert=True)
            return

    if action == "open":
        async with SessionLocal() as session:
            post = await posts_repo.get_post(session, post_id)
        await cb.answer()
        await show_preview(bot, cb.message.chat.id, post)
        return

    if action == "slot":
        await cb.answer()
        await schedule_nearest(bot, cb.message.chat.id, post_id)
        return

    if action == "date":
        await state.set_state(Flow.manual_date)
        await state.update_data(post_id=post_id)
        await cb.answer()
        await cb.message.answer("Пришлите дату: ГГГГ-ММ-ДД ЧЧ:ММ")
        return

    if action == "now":
        await cb.answer("Публикую…")
        ok, err = await publish_post(bot, post_id)
        await cb.message.answer("✅ Опубликовано." if ok else f"❌ Ошибка: {err}")
        return

    if action == "imp":
        async with SessionLocal() as session:
            post = await posts_repo.get_post(session, post_id)
            post.is_important = not post.is_important
            await session.commit()
            now_important = post.is_important
        await cb.answer("Важность изменена")
        await cb.message.answer(f"Важность поста #{post_id}: {'да' if now_important else 'нет'}")
        return

    if action == "del":
        async with SessionLocal() as session:
            post = await posts_repo.get_post(session, post_id)
            post.status = PostStatus.cancelled
            post.scheduled_at = None
            await session.commit()
        await cb.answer("Убрано из очереди")
        await cb.message.answer(f"Пост #{post_id} убран из очереди.")
        return
