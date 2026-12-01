from __future__ import annotations

from dataclasses import dataclass

from api.models import Category, WordCategory
from api.tests.helpers.category_owner_support import _make_user, _word


@dataclass(frozen=True)
class ListSeed:
    alice: object
    bob: object
    topic: Category
    alice_ids: tuple[int, ...]
    bob_deck: Category


@dataclass(frozen=True)
class HiddenSeed:
    alice: object
    bob: object
    deck: Category


def seed_list_categories() -> ListSeed:
    alice, bob = _pair_users()
    topic = Category.objects.create(name="Food, Cooking & Dining")
    Category.objects.create(name="HSK 1")
    return ListSeed(
        alice=alice,
        bob=bob,
        topic=topic,
        alice_ids=_alice_deck_ids(alice),
        bob_deck=Category.objects.create(name="talk to their parents", owner=bob),
    )


def _pair_users():
    alice = _make_user(email="alice@example.com", password="s3cret-alice")
    bob = _make_user(email="bob@example.com", password="s3cret-bob")
    return alice, bob


def _alice_deck_ids(alice) -> tuple[int, ...]:
    alice_deck = Category.objects.create(name="talk to their parents", owner=alice)
    alice_hsk = Category.objects.create(name="HSK dinner plans", owner=alice)
    return (alice_deck.id, alice_hsk.id)


def seed_hidden_deck() -> HiddenSeed:
    alice, bob = _pair_users()
    word = _word()
    deck = Category.objects.create(name="talk to their parents", owner=alice)
    WordCategory.objects.create(word=word, category=deck)
    return HiddenSeed(alice=alice, bob=bob, deck=deck)
