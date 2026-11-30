"""Bulk upsert words for one HSK seed batch."""

from __future__ import annotations

from django.db import models

from api.models import Category, Word
from api.services.hsk_seed_links import add_missing_links
from api.services.hsk_seed_types import CardList, CardsByKey, NamesByKey, WordsByKey
from api.services.hsk_seed_util import category_name_for_level
from api.services.hsk_seed_word_rows import UPDATE_FIELDS, apply_card_fields, word_from_card

BATCH_SIZE = 100


def seed_word_batch(
    cards: CardList,
    categories: dict[str, Category],
) -> tuple[int, int, int]:
    """Bulk upsert words and add their category links for one batch of cards."""
    indexed = _index_cards(cards)
    synced = _sync_words(indexed[0])
    link_count = add_missing_links(indexed[0], indexed[1], synced[2], categories)
    return synced[0], synced[1], link_count


def _sync_words(cards_by_key: CardsByKey) -> tuple[int, int, WordsByKey]:
    words_by_key = _existing_words(cards_by_key)
    created = _create_missing_words(cards_by_key, words_by_key)
    if created:
        words_by_key = _existing_words(cards_by_key)
    updated_count = _update_existing_words(cards_by_key, words_by_key, created)
    return len(created), updated_count, words_by_key


def _index_cards(cards: CardList) -> tuple[CardsByKey, NamesByKey]:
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


def _existing_words(cards_by_key: CardsByKey) -> WordsByKey:
    query = models.Q()
    for chinese, pinyin in cards_by_key:
        query |= models.Q(chinese=chinese, pinyin=pinyin)
    words_by_key: WordsByKey = {}
    # Keep the first matching existing row, as get_or_create() would.
    for existing in Word.objects.filter(query).order_by("id"):
        words_by_key.setdefault((existing.chinese, existing.pinyin), existing)
    return words_by_key


def _create_missing_words(cards_by_key: CardsByKey, words_by_key: WordsByKey) -> list[Word]:
    new_words = [
        word_from_card(key, card) for key, card in cards_by_key.items() if key not in words_by_key
    ]
    if new_words:
        Word.objects.bulk_create(new_words, batch_size=BATCH_SIZE)
    return new_words


def _update_existing_words(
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
        if apply_card_fields(word, card):
            updated.append(word)
    if updated:
        Word.objects.bulk_update(updated, list(UPDATE_FIELDS), batch_size=BATCH_SIZE)
    return len(updated)
