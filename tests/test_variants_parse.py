from __future__ import annotations

from app.services.openai_service import parse_variants


def test_parses_clean_json():
    content = (
        '{"variants":[{"label":"короткий","text":"А"},'
        '{"label":"средний","text":"Б"},'
        '{"label":"цепляющий","text":"В"}]}'
    )
    result = parse_variants(content)
    assert result == [("короткий", "А"), ("средний", "Б"), ("цепляющий", "В")]


def test_extracts_json_embedded_in_prose():
    content = 'Вот результат:\n{"variants":[{"label":"x","text":"hello"}]}\nГотово.'
    result = parse_variants(content)
    assert result == [("x", "hello")]


def test_plain_text_fallback_splits_paragraphs():
    content = "Первый вариант\n\nВторой вариант\n\nТретий вариант"
    result = parse_variants(content)
    assert [t for _, t in result] == ["Первый вариант", "Второй вариант", "Третий вариант"]
    assert result[0][0] == "короткий"


def test_empty_returns_empty_list():
    assert parse_variants("") == []
    assert parse_variants(None) == []


def test_drops_empty_text_and_limits_to_three():
    content = (
        '{"variants":[{"label":"a","text":""},{"label":"b","text":"один"},'
        '{"label":"c","text":"два"},{"label":"d","text":"три"},{"label":"e","text":"четыре"}]}'
    )
    result = parse_variants(content)
    assert len(result) == 3
    assert ("a", "") not in result
