"""Small shared helpers for HSK seeding."""

from __future__ import annotations

from typing import Any


def category_name_for_level(level: int) -> str:
    if level == 7:
        return "HSK 7+"
    return f"HSK {level}"


def batches(cards: list[Any], size: int):
    for start in range(0, len(cards), size):
        yield cards[start : start + size]
