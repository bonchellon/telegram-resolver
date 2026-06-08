from __future__ import annotations

from aiogram.filters.callback_data import CallbackData


class StyleCB(CallbackData, prefix="style"):
    draft_id: int
    style: str


class VarCB(CallbackData, prefix="var"):
    # action: pick | regen | shorten | harder | calmer | applied | edit | cancel
    draft_id: int
    action: str
    idx: int = -1


class PreviewCB(CallbackData, prefix="prev"):
    # action: schedule | queue | important | now | nearest | manual | edit | regen | cancel | retry
    post_id: int
    action: str


class QueueFilterCB(CallbackData, prefix="qf"):
    scope: str  # today | tomorrow | week | all


class QueueCB(CallbackData, prefix="q"):
    # action: open | slot | date | del | now | imp
    post_id: int
    action: str


class AdminCB(CallbackData, prefix="adm"):
    action: str  # add | remove
    telegram_id: int = 0


class SchedCB(CallbackData, prefix="sch"):
    action: str  # add | del | clear
    slot_id: int = 0


class StyleExCB(CallbackData, prefix="sex"):
    action: str  # add | list | del | clear
    ex_id: int = 0


class SettingsCB(CallbackData, prefix="set"):
    action: str  # channel | prompt
