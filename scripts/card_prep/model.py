"""Card row identity and prep merge helpers."""

from __future__ import annotations

from typing import Any, TypedDict

ENGLISH_BASIC_MAX = 255

KEY_HSK = "hsk_level"
KEY_SIMPLIFIED = "simplified"
KEY_CHINESE = "chinese"
KEY_PINYIN = "pinyin"
KEY_ENGLISH = "english_basic"
KEY_CATEGORY = "category"
KEY_EXCLUDE = "exclude"
KEY_CATEGORIES = "categories"


class Card(TypedDict):
    hsk_level: int
    simplified: str
    chinese: str
    pinyin: str
    english_basic: str


def format_word(card: Card) -> str:
    return f"""
        Simplified: {card[KEY_SIMPLIFIED]}
        Traditional: {card[KEY_CHINESE]}
        Pinyin: {card[KEY_PINYIN]}
        English: {card[KEY_ENGLISH]}
        HSK Level: {card[KEY_HSK]}
    """


def prep_row(card: Card, analysis: dict[str, Any]) -> dict[str, Any]:
    """Merge source card + LLM analysis into a ready-to-import row."""
    example = analysis["example_sentence"]
    meaning = str(analysis["meaning"]).strip()[:ENGLISH_BASIC_MAX]
    return {
        KEY_HSK: card[KEY_HSK],
        KEY_SIMPLIFIED: card[KEY_SIMPLIFIED],
        KEY_CHINESE: card[KEY_CHINESE],
        KEY_PINYIN: card[KEY_PINYIN],
        KEY_ENGLISH: meaning,
        "example_sentence_traditional": example["traditional"],
        "example_sentence_simplified": example["simplified"],
        "example_sentence_pinyin": example["pinyin"],
        "example_sentence_english": example["english"],
        KEY_CATEGORIES: analysis[KEY_CATEGORY],
        KEY_EXCLUDE: bool(analysis[KEY_EXCLUDE]),
    }


def card_key(row: dict[str, Any]) -> tuple[int, str, str, str]:
    """Identity used to resume without re-calling the LLM."""
    return (
        int(row[KEY_HSK]),
        str(row[KEY_SIMPLIFIED]),
        str(row[KEY_CHINESE]),
        str(row[KEY_PINYIN]),
    )
