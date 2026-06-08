from __future__ import annotations

from aiogram import Bot, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.db.base import SessionLocal
from app.handlers.flow import create_post_from_text, run_generation, show_preview
from app.handlers.states import Flow
from app.keyboards.callbacks import StyleCB, VarCB
from app.models.models import PostStatus
from app.repositories import drafts as drafts_repo
from app.repositories import posts as posts_repo
from app.repositories import variants as variants_repo

router = Router(name="generation")


@router.callback_query(StyleCB.filter())
async def on_style(cb: CallbackQuery, callback_data: StyleCB, bot: Bot, state: FSMContext) -> None:
    await state.clear()
    async with SessionLocal() as session:
        await drafts_repo.set_style(session, callback_data.draft_id, callback_data.style)
    await cb.answer()
    await run_generation(bot, cb.message.chat.id, callback_data.draft_id)


@router.callback_query(VarCB.filter())
async def on_variant(cb: CallbackQuery, callback_data: VarCB, bot: Bot, state: FSMContext) -> None:
    draft_id = callback_data.draft_id
    action = callback_data.action

    if action == "cancel":
        async with SessionLocal() as session:
            await drafts_repo.set_status(session, draft_id, PostStatus.cancelled)
        await cb.answer("Отменено")
        await cb.message.answer("Черновик отменён.")
        return

    if action == "regen":
        await cb.answer("Генерирую…")
        await run_generation(bot, cb.message.chat.id, draft_id)
        return

    if action in ("shorten", "harder", "calmer", "applied"):
        await cb.answer("Применяю…")
        await run_generation(bot, cb.message.chat.id, draft_id, transform=action)
        return

    if action == "edit":
        await state.set_state(Flow.manual_edit_draft)
        await state.update_data(draft_id=draft_id)
        await cb.answer()
        await cb.message.answer("Пришлите свой финальный текст поста.")
        return

    if action == "pick":
        async with SessionLocal() as session:
            variant = await variants_repo.get_variant(session, draft_id, callback_data.idx)
            draft = await drafts_repo.get_draft(session, draft_id)
            if not variant or not draft:
                await cb.answer("Вариант не найден", show_alert=True)
                return
            post = await create_post_from_text(session, draft, variant.text)
            post_id = post.id
        await cb.answer("Вариант выбран")
        async with SessionLocal() as session:
            post = await posts_repo.get_post(session, post_id)
        await show_preview(bot, cb.message.chat.id, post)
        return


@router.message(Flow.manual_edit_draft)
async def on_manual_edit_draft(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    draft_id = data.get("draft_id")
    text = message.text or message.caption or ""
    if not text:
        await message.answer("Нужен текст поста.")
        return
    async with SessionLocal() as session:
        draft = await drafts_repo.get_draft(session, draft_id)
        if not draft:
            await state.clear()
            await message.answer("Черновик не найден.")
            return
        post = await create_post_from_text(session, draft, text)
        post_id = post.id
    await state.clear()
    async with SessionLocal() as session:
        post = await posts_repo.get_post(session, post_id)
    await show_preview(bot, message.chat.id, post)
