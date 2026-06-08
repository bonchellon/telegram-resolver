from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.keyboards.callbacks import (
    AdminCB,
    PreviewCB,
    QueueCB,
    QueueFilterCB,
    SchedCB,
    SettingsCB,
    StyleCB,
    StyleExCB,
    VarCB,
)
from app.models.models import Admin, Post, ScheduleSlot, StyleExample
from app.prompts.styles import STYLES
from app.utils.dt import WEEKDAYS_RU, fmt_local


def style_kb(draft_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, meta in STYLES.items():
        builder.button(text=meta["label"], callback_data=StyleCB(draft_id=draft_id, style=key))
    builder.button(text="❌ Отмена", callback_data=VarCB(draft_id=draft_id, action="cancel"))
    builder.adjust(2)
    return builder.as_markup()


def variants_kb(draft_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="1️⃣ Вариант 1", callback_data=VarCB(draft_id=draft_id, action="pick", idx=0))
    builder.button(text="2️⃣ Вариант 2", callback_data=VarCB(draft_id=draft_id, action="pick", idx=1))
    builder.button(text="3️⃣ Вариант 3", callback_data=VarCB(draft_id=draft_id, action="pick", idx=2))
    builder.button(text="🔄 Перегенерировать", callback_data=VarCB(draft_id=draft_id, action="regen"))
    builder.button(text="✂️ Укоротить", callback_data=VarCB(draft_id=draft_id, action="shorten"))
    builder.button(text="🔥 Жёстче", callback_data=VarCB(draft_id=draft_id, action="harder"))
    builder.button(text="🧊 Спокойнее", callback_data=VarCB(draft_id=draft_id, action="calmer"))
    builder.button(text="🛠 Прикладнее", callback_data=VarCB(draft_id=draft_id, action="applied"))
    builder.button(text="✍️ Редактировать вручную", callback_data=VarCB(draft_id=draft_id, action="edit"))
    builder.button(text="❌ Отменить", callback_data=VarCB(draft_id=draft_id, action="cancel"))
    builder.adjust(3, 1, 2, 2, 1, 1)
    return builder.as_markup()


def preview_kb(post_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🗓 Запланировать", callback_data=PreviewCB(post_id=post_id, action="schedule"))
    builder.button(text="📥 В очередь", callback_data=PreviewCB(post_id=post_id, action="queue"))
    builder.button(text="⚡️ Важное: опубликовать сразу", callback_data=PreviewCB(post_id=post_id, action="important"))
    builder.button(text="✍️ Редактировать текст", callback_data=PreviewCB(post_id=post_id, action="edit"))
    builder.button(text="🔄 Перегенерировать", callback_data=PreviewCB(post_id=post_id, action="regen"))
    builder.button(text="❌ Отменить", callback_data=PreviewCB(post_id=post_id, action="cancel"))
    builder.adjust(1, 1, 1, 2, 1)
    return builder.as_markup()


def schedule_choice_kb(post_id: int, include_now: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if include_now:
        builder.button(text="⚡️ Опубликовать сейчас", callback_data=PreviewCB(post_id=post_id, action="now"))
    builder.button(text="⏭ Ближайший слот", callback_data=PreviewCB(post_id=post_id, action="nearest"))
    builder.button(text="📅 Выбрать дату вручную", callback_data=PreviewCB(post_id=post_id, action="manual"))
    builder.adjust(1)
    return builder.as_markup()


def retry_kb(post_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔁 Повторить", callback_data=PreviewCB(post_id=post_id, action="retry"))
    return builder.as_markup()


def queue_filter_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Сегодня", callback_data=QueueFilterCB(scope="today"))
    builder.button(text="Завтра", callback_data=QueueFilterCB(scope="tomorrow"))
    builder.button(text="Неделя", callback_data=QueueFilterCB(scope="week"))
    builder.button(text="Все", callback_data=QueueFilterCB(scope="all"))
    builder.adjust(2, 2)
    return builder.as_markup()


def queue_item_kb(post_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="👁 Превью", callback_data=QueueCB(post_id=post_id, action="open"))
    builder.button(text="⏭ В след. слот", callback_data=QueueCB(post_id=post_id, action="slot"))
    builder.button(text="📅 Дата", callback_data=QueueCB(post_id=post_id, action="date"))
    builder.button(text="⚡️ Сейчас", callback_data=QueueCB(post_id=post_id, action="now"))
    builder.button(text="⭐️ Важность", callback_data=QueueCB(post_id=post_id, action="imp"))
    builder.button(text="🗑 Удалить", callback_data=QueueCB(post_id=post_id, action="del"))
    builder.adjust(2, 2, 2)
    return builder.as_markup()


def admins_kb(admins: list[Admin]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить админа", callback_data=AdminCB(action="add"))
    for admin in admins:
        title = admin.username or str(admin.telegram_id)
        builder.button(
            text=f"🗑 {title}",
            callback_data=AdminCB(action="remove", telegram_id=admin.telegram_id),
        )
    builder.adjust(1)
    return builder.as_markup()


def schedule_kb(slots: list[ScheduleSlot]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить слот", callback_data=SchedCB(action="add"))
    builder.button(text="🧹 Очистить", callback_data=SchedCB(action="clear"))
    for slot in slots:
        label = f"🗑 {WEEKDAYS_RU[slot.day_of_week]} {slot.hour:02d}:{slot.minute:02d}"
        builder.button(text=label, callback_data=SchedCB(action="del", slot_id=slot.id))
    builder.adjust(2)
    return builder.as_markup()


def style_examples_kb(examples: list[StyleExample]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить пример", callback_data=StyleExCB(action="add"))
    builder.button(text="🧹 Очистить примеры", callback_data=StyleExCB(action="clear"))
    for ex in examples:
        preview = (ex.text[:30] + "…") if len(ex.text) > 30 else ex.text
        builder.button(text=f"🗑 {preview}", callback_data=StyleExCB(action="del", ex_id=ex.id))
    builder.adjust(2)
    return builder.as_markup()


def settings_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📢 Изменить канал", callback_data=SettingsCB(action="channel"))
    builder.button(text="🧠 Изменить системный промпт", callback_data=SettingsCB(action="prompt"))
    builder.adjust(1)
    return builder.as_markup()


def post_line(post: Post) -> str:
    """One-line summary used in the queue/calendar listing."""
    preview = (post.final_text or "").strip().replace("\n", " ")
    preview = (preview[:80] + "…") if len(preview) > 80 else (preview or "(без текста)")
    has_media = "📎" if post.media_type.value != "text" else "—"
    star = "⭐️" if post.is_important else ""
    return (
        f"🕒 {fmt_local(post.scheduled_at)} {star}\n"
        f"#{post.id} [{post.status.value}] медиа:{has_media}\n{preview}"
    )
