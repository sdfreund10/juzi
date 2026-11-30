"""Validate prepped HSK card JSON into seed-ready rows."""

from __future__ import annotations

from typing import Any

from django.core.management.base import CommandError

from api.services.hsk_seed_parse_categories import categories_from_row
from api.services.hsk_seed_types import CardList, CardRow

TEXT_FIELD_MAX = 255
HSK_LEVEL_MIN = 1
HSK_LEVEL_MAX = 7

EXAMPLE_FIELDS = (
    "example_sentence_traditional",
    "example_sentence_simplified",
    "example_sentence_pinyin",
    "example_sentence_english",
)

REQUIRED_TEXT_FIELDS = ("chinese", "simplified", "pinyin", "english_basic")


def parse_cards(payload: Any) -> CardList:
    if not isinstance(payload, list):
        raise CommandError("Cards data must be a JSON array")
    return [_parse_card(index, row) for index, row in enumerate(payload)]


def _parse_card(index: int, row: Any) -> CardRow:
    if not isinstance(row, dict):
        raise CommandError(f"cards[{index}] must be an object")

    return {
        "hsk_level": _hsk_level(index, row),
        **_required_texts(index, row),
        "categories": categories_from_row(index, row),
        "exclude": _exclude_flag(index, row),
        **_example_fields(index, row),
    }


def _hsk_level(index: int, row: CardRow) -> int:
    try:
        level = row["hsk_level"]
    except KeyError as exc:
        raise CommandError(f"cards[{index}] missing/invalid fields: {exc}") from exc
    if not isinstance(level, int):
        raise CommandError(f"cards[{index}].hsk_level must be an integer from 1 to 7")
    if level < HSK_LEVEL_MIN or level > HSK_LEVEL_MAX:
        raise CommandError(f"cards[{index}].hsk_level must be an integer from 1 to 7")
    return level


def _required_texts(index: int, row: CardRow) -> dict[str, str]:
    try:
        raw = {field: row[field] for field in REQUIRED_TEXT_FIELDS}
    except KeyError as exc:
        raise CommandError(f"cards[{index}] missing/invalid fields: {exc}") from exc

    if any(not isinstance(value, str) for value in raw.values()):
        raise CommandError(f"cards[{index}] text fields must be strings")

    texts = {field: value.strip() for field, value in raw.items()}
    texts["english_basic"] = texts["english_basic"][:TEXT_FIELD_MAX]
    if any(not texts[field] for field in REQUIRED_TEXT_FIELDS):
        raise CommandError(f"cards[{index}] has an empty or invalid required field")
    return texts


def _exclude_flag(index: int, row: CardRow) -> bool:
    excluded = row.get("exclude", False)
    if not isinstance(excluded, bool):
        raise CommandError(f"cards[{index}].exclude must be a boolean")
    return excluded


def _example_fields(index: int, row: CardRow) -> dict[str, str]:
    examples: dict[str, str] = {}
    for field in EXAMPLE_FIELDS:
        raw = row.get(field, "")
        if raw is None:
            raw = ""
        if not isinstance(raw, str):
            raise CommandError(f"cards[{index}].{field} must be a string")
        value = raw.strip()
        if len(value) > TEXT_FIELD_MAX:
            raise CommandError(f"cards[{index}].{field} exceeds 255 characters")
        examples[field] = value
    return examples
