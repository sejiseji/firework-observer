from __future__ import annotations


def city_line_color(color: int, *, index: int) -> int:
    """Static CITY-only dimming; retain a few bright windows/signs."""
    if color == 5:
        return 1
    if color in (7, 10):
        return color if index % 8 == 0 else 5
    return color
