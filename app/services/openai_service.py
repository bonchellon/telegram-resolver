from __future__ import annotations

import json
import re

from openai import AsyncOpenAI

from app.config import settings
from app.prompts import build_system_prompt
from app.prompts.styles import TRANSFORMS

_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


def parse_variants(content: str | None) -> list[tuple[str, str]]:
    """Parse the model response into a list of (label, text) variants.

    Robust to extra prose around JSON and to a plain-text fallback.
    """
    if not content:
        return []

    data = None
    try:
        data = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
            except json.JSONDecodeError:
                data = None

    result: list[tuple[str, str]] = []
    if isinstance(data, dict) and isinstance(data.get("variants"), list):
        for item in data["variants"]:
            if isinstance(item, dict):
                label = str(item.get("label", "")).strip() or "вариант"
                text = str(item.get("text", "")).strip()
                result.append((label, text))
            elif isinstance(item, str):
                result.append(("вариант", item.strip()))

    if not result:
        labels = ["короткий", "средний", "цепляющий"]
        chunks = [c.strip() for c in re.split(r"\n\s*\n", content.strip()) if c.strip()]
        for i, chunk in enumerate(chunks[:3]):
            result.append((labels[i] if i < len(labels) else "вариант", chunk))

    return [(label, text) for label, text in result if text][:3]


async def generate(
    source_text: str,
    style_key: str,
    examples: list[str] | None = None,
    extra: str | None = None,
    transform: str | None = None,
) -> list[tuple[str, str]]:
    """Call OpenAI to rewrite the source text and return up to 3 variants."""
    system = build_system_prompt(style_key, examples, extra)
    user = f"Исходный материал для переписывания:\n\n{source_text.strip() or '(текста нет)'}"
    if transform:
        user += f"\n\nДополнительное требование: {TRANSFORMS.get(transform, transform)}"

    response = await get_client().chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.8,
        response_format={"type": "json_object"},
    )
    return parse_variants(response.choices[0].message.content)
