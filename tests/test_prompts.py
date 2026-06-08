from __future__ import annotations

from app.prompts import build_system_prompt
from app.prompts.styles import STYLES


def test_includes_style_guide_and_output_instruction():
    prompt = build_system_prompt("hard", [], None)
    assert STYLES["hard"]["guide"] in prompt
    assert "JSON" in prompt
    assert "русск" in prompt.lower()


def test_unknown_style_falls_back_to_default():
    prompt = build_system_prompt("does-not-exist", [], None)
    assert STYLES["applied"]["guide"] in prompt


def test_examples_and_extra_are_injected():
    prompt = build_system_prompt(
        "custom",
        ["Пример первого поста", "Пример второго поста"],
        extra="Дополнительное правило стиля",
    )
    assert "Пример первого поста" in prompt
    assert "Пример второго поста" in prompt
    assert "Дополнительное правило стиля" in prompt


def test_empty_examples_are_ignored():
    prompt = build_system_prompt("short", ["", "   "], None)
    assert "Примеры постов автора" not in prompt
