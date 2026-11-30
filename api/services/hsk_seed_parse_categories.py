"""Category field validation for prepped HSK cards."""

from __future__ import annotations

from typing import Any

from django.core.management.base import CommandError

from api.services.hsk_seed_types import CardRow

CATEGORY_NAME_MAX = 100


def categories_from_row(index: int, row: CardRow) -> list[str]:
    raw_categories = _raw_category_list(index, row)
    categories: list[str] = []
    for name in raw_categories:
        normalized = _normalized_category(index, name)
        if normalized not in categories:
            categories.append(normalized)
    return categories


def _raw_category_list(index: int, row: CardRow) -> list[Any]:
    raw_categories = row.get("categories", [])
    if isinstance(raw_categories, str):
        return [raw_categories]
    if not isinstance(raw_categories, list):
        raise CommandError(f"cards[{index}].categories must be a string or array of strings")
    return raw_categories


def _normalized_category(index: int, name: Any) -> str:
    if not isinstance(name, str) or not name.strip():
        raise CommandError(f"cards[{index}].categories contains an invalid category")
    normalized = name.strip()
    if len(normalized) > CATEGORY_NAME_MAX:
        raise CommandError(f"cards[{index}] category name exceeds 100 characters")
    return normalized
