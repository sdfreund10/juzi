from __future__ import annotations

from api.models import Category, Word, WordCategory
from api.tests.helpers.deck_actions import store_embedding
from api.tests.helpers.vectors import filled_vector, vector_at
from api.tests.helpers.words import create_word


def _link(word: Word, categories: tuple[Category, Category]) -> None:
    for category in categories:
        WordCategory.objects.create(word=word, category=category)


def seed_rank_catalog() -> tuple[Word, Word, Word, list]:
    categories = (
        Category.objects.create(name="Food, Cooking & Dining"),
        Category.objects.create(name="HSK 1"),
    )
    close_low = create_word(
        chinese="配偶",
        pinyin="pèi'ǒu",
        english_basic="spouse",
        hsk_level=5,
        example_sentence_english="UNIQUE EXAMPLE SENTENCE",
    )
    far_long = create_word(chinese="巨大", pinyin="jùdà", english_basic="huge", hsk_level=4)
    close_high = create_word(chinese="父母", pinyin="fùmǔ", english_basic="parents", hsk_level=2)
    for word in (close_low, far_long, close_high):
        _link(word, categories)
    store_embedding(close_low, vector_at(0, 0.2))
    store_embedding(far_long, [3.0, 4.0, *filled_vector(0.0)[2:]])
    store_embedding(close_high, vector_at(0, 0.2))
    return close_low, far_long, close_high, list(Word.objects.order_by("id").values())
