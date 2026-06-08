from __future__ import annotations

from app.prompts.base import BASE_PERSONA, FORMAT_RULES, OUTPUT_INSTRUCTION
from app.prompts.styles import DEFAULT_STYLE, STYLES


def build_system_prompt(
    style_key: str,
    examples: list[str] | None = None,
    extra: str | None = None,
) -> str:
    """Assemble the full system prompt from persona, style, examples and rules."""
    meta = STYLES.get(style_key) or STYLES[DEFAULT_STYLE]
    parts: list[str] = [BASE_PERSONA, meta["guide"], FORMAT_RULES]

    cleaned = [e.strip() for e in (examples or []) if e and e.strip()]
    if cleaned:
        joined = "\n\n---\n\n".join(cleaned)
        parts.append(
            "Примеры постов автора — ориентируйся на их тон, ритм и лексику:\n\n" + joined
        )

    if extra and extra.strip():
        parts.append(extra.strip())

    parts.append(OUTPUT_INSTRUCTION)
    return "\n\n".join(parts)
