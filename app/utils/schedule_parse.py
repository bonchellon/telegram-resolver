from __future__ import annotations

DAY_MAP: dict[str, int] = {
    "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
    "пн": 0, "вт": 1, "ср": 2, "чт": 3, "пт": 4, "сб": 5, "вс": 6,
}


def parse_days(spec: str) -> list[int]:
    spec = spec.strip().lower()
    result: set[int] = set()
    for token in spec.split(","):
        token = token.strip()
        if not token:
            continue
        if "-" in token:
            a, b = token.split("-", 1)
            a, b = a.strip(), b.strip()
            if a in DAY_MAP and b in DAY_MAP:
                i, j = DAY_MAP[a], DAY_MAP[b]
                d = i
                # walk forward (wrapping the week) until we hit j
                for _ in range(7):
                    result.add(d)
                    if d == j:
                        break
                    d = (d + 1) % 7
        elif token in DAY_MAP:
            result.add(DAY_MAP[token])
    return sorted(result)


def parse_times(spec: str) -> list[tuple[int, int]]:
    times: list[tuple[int, int]] = []
    for token in spec.replace(" ", "").split(","):
        token = token.strip()
        if not token:
            continue
        try:
            hh, mm = token.split(":")
            hour, minute = int(hh), int(mm)
        except (ValueError, IndexError):
            continue
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            times.append((hour, minute))
    return times


def parse_slot_input(text: str) -> list[tuple[int, int, int]]:
    """Parse a line like 'Mon-Fri 11:00,15:00,19:00' into (dow, hour, minute) tuples."""
    parts = text.strip().split(None, 1)
    if len(parts) < 2:
        return []
    days = parse_days(parts[0])
    times = parse_times(parts[1])
    return [(d, h, m) for d in days for (h, m) in times]
