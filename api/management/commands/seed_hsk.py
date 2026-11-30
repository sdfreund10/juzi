from __future__ import annotations

import os
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from api.models import Category
from api.services.hsk_seed_load import load_cards
from api.services.hsk_seed_types import CardList
from api.services.hsk_seed_util import batches, category_name_for_level
from api.services.hsk_seed_words import BATCH_SIZE, seed_word_batch

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CARDS = ROOT / "data" / "hsk" / "prepped_cards.json"
REMOTE_CARDS_URL = "https://juzi-data.sfo3.digitaloceanspaces.com/prepped_cards.json"


class Command(BaseCommand):
    help = "Seed words and HSK/study categories from prepped HSK card data"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=Path,
            default=DEFAULT_CARDS,
            help=f"Local prepped cards JSON (default: {DEFAULT_CARDS})",
        )
        parser.add_argument(
            "--url",
            default=None,
            help=f"Remote JSON URL fallback (default: ${REMOTE_CARDS_URL})",
        )

    def handle(self, *args, **options):  # noqa: WPS110
        path: Path = options["file"].expanduser().resolve()
        url = options["url"] or os.getenv("HSK_PREPPED_CARDS_URL", REMOTE_CARDS_URL)
        cards, source = load_cards(path, url)
        self._write_done(cards, source, self._seed(cards))

    def _write_done(self, cards: CardList, source: str, counts: tuple[int, int, int]) -> None:
        created_words, updated_words, created_links = counts
        category_count = len(_used_category_names(cards))
        self.stdout.write(
            f"Seeded {len(cards)} cards from {source} across "
            f"{category_count} categories: "
            f"created {created_words} words, updated {updated_words}, "
            f"linked {created_links}."
        )
        self.stdout.write(self.style.SUCCESS("Done."))

    def _seed(self, cards: CardList) -> tuple[int, int, int]:
        used_names = _used_category_names(cards)
        with transaction.atomic():
            categories = _ensure_categories(used_names)
            return _run_batches(cards, categories)


def _ensure_categories(used_names: set[str]) -> dict[str, Category]:
    Category.objects.bulk_create(
        [Category(name=name) for name in used_names],
        batch_size=BATCH_SIZE,
        ignore_conflicts=True,
    )
    return {category.name: category for category in Category.objects.filter(name__in=used_names)}


def _run_batches(cards: CardList, categories: dict[str, Category]) -> tuple[int, int, int]:
    totals = [0, 0, 0]
    _accumulate_batches(cards, categories, totals)
    return totals[0], totals[1], totals[2]


def _accumulate_batches(
    cards: CardList,
    categories: dict[str, Category],
    totals: list[int],
) -> None:
    for card_batch in batches(cards, BATCH_SIZE):
        _add_counts(totals, seed_word_batch(card_batch, categories))


def _add_counts(totals: list[int], counts: tuple[int, int, int]) -> None:
    totals[0] += counts[0]
    totals[1] += counts[1]
    totals[2] += counts[2]


def _used_category_names(cards: CardList) -> set[str]:
    names = {name for card in cards for name in card["categories"]}
    names.update(
        category_name_for_level(card["hsk_level"]) for card in cards if not card["exclude"]
    )
    return names
