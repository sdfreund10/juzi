"""Bulk upsert words and category links for HSK seed batches."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from django.db import models

from api.models import Category, Word, WordCategory
from api.services.hsk_seed.parse import CardList, CardRow

BATCH_SIZE = 100

type WordKey = tuple[str, str]
type CardsByKey = dict[WordKey, CardRow]
type NamesByKey = dict[WordKey, set[str]]
type WordsByKey = dict[WordKey, Word]
type LinkPair = tuple[int, int]
type LinkSet = set[LinkPair]

UPDATE_FIELDS = (
    "simplified",
    "english_basic",
    "hsk_level",
    "example_sentence_traditional",
    "example_sentence_simplified",
    "example_sentence_pinyin",
    "example_sentence_english",
)


def category_name_for_level(level: int) -> str:
    if level == 7:
        return "HSK 7+"
    return f"HSK {level}"


def batches(cards: list[Any], size: int) -> Iterator[list[Any]]:
    for start in range(0, len(cards), size):
        yield cards[start : start + size]


def seed_word_batch(
    cards: CardList,
    categories: dict[str, Category],
) -> tuple[int, int, int]:
    """Bulk upsert words and add their category links for one batch of cards."""
    indexed = _Sync.index(cards)
    synced = _Sync.words(indexed[0])
    link_count = _Links.add_missing(
        indexed[0],
        indexed[1],
        synced[2],
        categories,
    )
    return synced[0], synced[1], link_count


class _Sync:
    """Index cards and bulk create/update Word rows."""

    @classmethod
    def index(cls, cards: CardList) -> tuple[CardsByKey, NamesByKey]:
        cards_by_key: CardsByKey = {}
        names_by_key: NamesByKey = {}
        for card in cards:
            key = (card["chinese"], card["pinyin"])
            cards_by_key[key] = card
            names = names_by_key.setdefault(key, set())
            if not card["exclude"]:
                names.add(category_name_for_level(card["hsk_level"]))
            names.update(card["categories"])
        return cards_by_key, names_by_key

    @classmethod
    def words(cls, cards_by_key: CardsByKey) -> tuple[int, int, WordsByKey]:
        words_by_key = cls._existing(cards_by_key)
        created = cls._create_missing(cards_by_key, words_by_key)
        if created:
            words_by_key = cls._existing(cards_by_key)
        updated_count = cls._update_existing(cards_by_key, words_by_key, created)
        return len(created), updated_count, words_by_key

    @classmethod
    def _existing(cls, cards_by_key: CardsByKey) -> WordsByKey:
        query = models.Q()
        for chinese, pinyin in cards_by_key:
            query |= models.Q(chinese=chinese, pinyin=pinyin)
        words_by_key: WordsByKey = {}
        # Keep the first matching existing row, as get_or_create() would.
        for existing in Word.objects.filter(query).order_by("id"):
            words_by_key.setdefault((existing.chinese, existing.pinyin), existing)
        return words_by_key

    @classmethod
    def _create_missing(
        cls,
        cards_by_key: CardsByKey,
        words_by_key: WordsByKey,
    ) -> list[Word]:
        new_words = [
            cls._word_from_card(key, card)
            for key, card in cards_by_key.items()
            if key not in words_by_key
        ]
        if new_words:
            Word.objects.bulk_create(new_words, batch_size=BATCH_SIZE)
        return new_words

    @classmethod
    def _update_existing(
        cls,
        cards_by_key: CardsByKey,
        words_by_key: WordsByKey,
        created: list[Word],
    ) -> int:
        created_keys = {(word.chinese, word.pinyin) for word in created}
        updated: list[Word] = []
        for key, card in cards_by_key.items():
            if key in created_keys:
                continue
            word = words_by_key[key]
            if cls._apply_card_fields(word, card):
                updated.append(word)
        if updated:
            Word.objects.bulk_update(updated, list(UPDATE_FIELDS), batch_size=BATCH_SIZE)
        return len(updated)

    @classmethod
    def _word_from_card(cls, key: WordKey, card: CardRow) -> Word:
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

    @classmethod
    def _apply_card_fields(cls, word: Word, card: CardRow) -> bool:
        changed = False
        for field in UPDATE_FIELDS:
            if getattr(word, field) != card[field]:
                setattr(word, field, card[field])
                changed = True
        return changed


class _Links:
    """Create missing word–category links for one seed batch."""

    @classmethod
    def add_missing(
        cls,
        cards_by_key: CardsByKey,
        category_names_by_key: NamesByKey,
        words_by_key: WordsByKey,
        categories: dict[str, Category],
    ) -> int:
        links_to_add = cls._planned(
            cards_by_key,
            category_names_by_key,
            words_by_key,
            categories,
        )
        missing_links = links_to_add - cls._existing(links_to_add)
        if missing_links:
            cls._bulk_create(missing_links)
        return len(missing_links)

    @classmethod
    def _planned(
        cls,
        cards_by_key: CardsByKey,
        category_names_by_key: NamesByKey,
        words_by_key: WordsByKey,
        categories: dict[str, Category],
    ) -> LinkSet:
        word_ids = {key: words_by_key[key].id for key in cards_by_key}
        return {
            (word_ids[key], categories[name].id)
            for key, names in category_names_by_key.items()
            for name in names
        }

    @classmethod
    def _existing(cls, links_to_add: LinkSet) -> LinkSet:
        return set(
            WordCategory.objects.filter(
                word_id__in={word_id for word_id, _category_id in links_to_add},
                category_id__in={category_id for _word_id, category_id in links_to_add},
            ).values_list("word_id", "category_id")
        )

    @classmethod
    def _bulk_create(cls, missing_links: LinkSet) -> None:
        WordCategory.objects.bulk_create(
            [
                WordCategory(word_id=word_id, category_id=category_id)
                for word_id, category_id in missing_links
            ],
            batch_size=BATCH_SIZE,
            ignore_conflicts=True,
        )
