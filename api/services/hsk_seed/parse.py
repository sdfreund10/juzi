"""Validate prepped HSK card JSON into seed-ready rows."""

from __future__ import annotations

from typing import Any

from django.core.management.base import CommandError

type CardRow = dict[str, Any]
type CardList = list[CardRow]

TEXT_FIELD_MAX = 255
HSK_LEVEL_MIN = 1
HSK_LEVEL_MAX = 7
CATEGORY_NAME_MAX = 100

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
    return [_CardParse.row(index, row) for index, row in enumerate(payload)]


class _CardParse:
    """Field validation for one prepped card object."""

    @classmethod
    def row(cls, index: int, row: Any) -> CardRow:
        if not isinstance(row, dict):
            raise CommandError(f"cards[{index}] must be an object")

        return {
            "hsk_level": cls._hsk_level(index, row),
            **cls._required_texts(index, row),
            "categories": cls.categories(index, row),
            "exclude": cls._exclude_flag(index, row),
            **cls._example_fields(index, row),
        }

    @classmethod
    def categories(cls, index: int, row: CardRow) -> list[str]:
        raw_categories = row.get("categories", [])
        if isinstance(raw_categories, str):
            raw_categories = [raw_categories]
        if not isinstance(raw_categories, list):
            raise CommandError(
                f"cards[{index}].categories must be a string or array of strings",
            )
        categories: list[str] = []
        for name in raw_categories:
            normalized = cls._normalized_category(index, name)
            if normalized not in categories:
                categories.append(normalized)
        return categories

    @classmethod
    def _hsk_level(cls, index: int, row: CardRow) -> int:
        try:
            level = row["hsk_level"]
        except KeyError as exc:
            raise CommandError(f"cards[{index}] missing/invalid fields: {exc}") from exc
        # bool is a subclass of int; reject it so JSON true/false cannot pass.
        if isinstance(level, bool) or not isinstance(level, int):
            raise CommandError(f"cards[{index}].hsk_level must be an integer from 1 to 7")
        if level < HSK_LEVEL_MIN or level > HSK_LEVEL_MAX:
            raise CommandError(f"cards[{index}].hsk_level must be an integer from 1 to 7")
        return level

    @classmethod
    def _required_texts(cls, index: int, row: CardRow) -> dict[str, str]:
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

    @classmethod
    def _exclude_flag(cls, index: int, row: CardRow) -> bool:
        excluded = row.get("exclude", False)
        if not isinstance(excluded, bool):
            raise CommandError(f"cards[{index}].exclude must be a boolean")
        return excluded

    @classmethod
    def _example_fields(cls, index: int, row: CardRow) -> dict[str, str]:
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

    @classmethod
    def _normalized_category(cls, index: int, name: Any) -> str:
        if not isinstance(name, str) or not name.strip():
            raise CommandError(f"cards[{index}].categories contains an invalid category")
        normalized = name.strip()
        if len(normalized) > CATEGORY_NAME_MAX:
            raise CommandError(f"cards[{index}] category name exceeds 100 characters")
        return normalized
