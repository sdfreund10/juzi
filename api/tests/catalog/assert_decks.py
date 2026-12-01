"""Assertions for decks, links, and sequences after a catalog roundtrip."""

from __future__ import annotations

from types import SimpleNamespace

from api.models import Category, UserWord, Word, WordCategory
from api.tests.catalog.constants import _FLAGGER, _LOVE, _PRIVATE, _TEA, _TOPIC, User


def assert_decks(story: SimpleNamespace) -> None:
    assert Word.objects.filter(chinese=_TEA).exists()
    assert not Word.objects.filter(chinese="本地").exists()
    assert Category.objects.filter(name=_TOPIC).exists()
    assert not Category.objects.filter(name="Local only").exists()
    owned = Category.objects.get(name=_PRIVATE)
    assert owned.owner_id == story.user.id


def assert_links(story: SimpleNamespace) -> None:
    owned = Category.objects.get(name=_PRIVATE)
    restored = Word.objects.get(chinese=_LOVE)
    assert not WordCategory.objects.filter(category=owned).exists()
    linked = WordCategory.objects.filter(word=restored, category__name=_TOPIC)
    assert linked.exists()
    assert UserWord.objects.count() == 0
    assert User.objects.filter(email=_FLAGGER).exists()


def assert_ids(story: SimpleNamespace) -> None:
    # Shared categories remap onto fresh ids, so sequences follow post-load MAX.
    word_ceiling = Word.objects.order_by("-id").values_list("id", flat=True).first()
    category_ceiling = Category.objects.order_by("-id").values_list("id", flat=True).first()
    created = Word.objects.create(chinese="新", pinyin="xīn", english_basic="new")
    added = Category.objects.create(name="Added after load", owner=story.user)
    assert created.id == word_ceiling + 1
    assert added.id == category_ceiling + 1
