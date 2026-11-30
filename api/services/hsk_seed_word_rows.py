"""Build and patch Word rows from validated HSK card dicts."""

from __future__ import annotations

from api.models import Word
from api.services.hsk_seed_types import CardRow

UPDATE_FIELDS = (
    "simplified",
    "english_basic",
    "hsk_level",
    "example_sentence_traditional",
    "example_sentence_simplified",
    "example_sentence_pinyin",
    "example_sentence_english",
)


def word_from_card(key: tuple[str, str], card: CardRow) -> Word:
    return Word(
        chinese=key[0],
        pinyin=key[1],
        simplified=card["simplified"],
        english_basic=card["english_basic"],
        hsk_level=card["hsk_level"],
        example_sentence_traditional=card["example_sentence_traditional"],
        example_sentence_simplified=card["example_sentence_simplified"],
        example_sentence_pinyin=card["example_sentence_pinyin"],
        example_sentence_english=card["example_sentence_english"],
    )


def apply_card_fields(word: Word, card: CardRow) -> bool:
    changed = False
    for field in UPDATE_FIELDS:
        if getattr(word, field) != card[field]:
            setattr(word, field, card[field])
            changed = True
    return changed
