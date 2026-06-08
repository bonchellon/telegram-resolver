from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class Flow(StatesGroup):
    # generation / preview
    manual_edit_draft = State()  # user types final text for a draft (data: draft_id)
    manual_edit_post = State()   # user edits an existing post's text (data: post_id)
    manual_date = State()        # user types a date for a post (data: post_id)
    # owner admin flows
    add_admin = State()
    add_example = State()
    add_slot = State()
    set_channel = State()
    set_prompt = State()
