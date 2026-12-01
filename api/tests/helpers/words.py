from __future__ import annotations

from api.models import Word


def create_word(**overrides: object) -> Word:
    fields: dict[str, object] = {
        "chinese": "茶",
        "pinyin": "chá",
        "english_basic": "tea",
        "hsk_level": 1,
        "example_sentence_english": "I drink tea.",
    }
    fields.update(overrides)
    return Word.objects.create(**fields)


def create_love_word(**overrides: object) -> Word:
    fields: dict[str, object] = {
        "chinese": "愛",
        "simplified": "爱",
        "pinyin": "ài",
        "english_basic": "to love",
        "hsk_level": 1,
        "example_sentence_english": "I love you.",
    }
    fields.update(overrides)
    return Word.objects.create(**fields)
