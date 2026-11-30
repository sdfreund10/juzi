"""Create missing word–category links for an HSK seed batch."""

from __future__ import annotations

from api.models import Category, WordCategory
from api.services.hsk_seed_types import CardsByKey, NamesByKey, WordsByKey

BATCH_SIZE = 100
type LinkPair = tuple[int, int]
type LinkSet = set[LinkPair]


def add_missing_links(
    cards_by_key: CardsByKey,
    category_names_by_key: NamesByKey,
    words_by_key: WordsByKey,
    categories: dict[str, Category],
) -> int:
    links_to_add = _planned_links(cards_by_key, category_names_by_key, words_by_key, categories)
    missing_links = links_to_add - _existing_link_pairs(links_to_add)
    if missing_links:
        _bulk_create_links(missing_links)
    return len(missing_links)


def _planned_links(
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


def _existing_link_pairs(links_to_add: LinkSet) -> LinkSet:
    return set(
        WordCategory.objects.filter(
            word_id__in=_link_firsts(links_to_add),
            category_id__in=_link_seconds(links_to_add),
        ).values_list("word_id", "category_id")
    )


def _link_firsts(links_to_add: LinkSet) -> set[int]:
    return {word_id for word_id, _category_id in links_to_add}


def _link_seconds(links_to_add: LinkSet) -> set[int]:
    return {category_id for _word_id, category_id in links_to_add}


def _bulk_create_links(missing_links: LinkSet) -> None:
    WordCategory.objects.bulk_create(
        [
            WordCategory(word_id=word_id, category_id=category_id)
            for word_id, category_id in missing_links
        ],
        batch_size=BATCH_SIZE,
        ignore_conflicts=True,
    )
