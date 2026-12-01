"""Shared category ids remap past owned local categories on load."""

from __future__ import annotations

from pathlib import Path

import pytest
from django.db import connection

from api.models import Category, Word, WordCategory
from api.tests.catalog.commands import run_dump, run_load
from api.tests.catalog.constants import (
    _CONFIRM,
    _FLAGGER,
    _HOST,
    _LOVE,
    _PINYIN,
    _PRIVATE,
    _TOPIC,
    User,
)
from api.tests.catalog.harness import Harness, database_url


def _occupy_shared_id(user: object, shared_id: int) -> Category:
    Word.objects.all().delete()
    Category.objects.filter(owner__isnull=True).delete()
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT setval(pg_get_serial_sequence('api_category', 'id'), %s, false)",
            [shared_id],
        )
    return Category.objects.create(name=_PRIVATE, owner=user)


def _assert_remapped(owned: Category) -> None:
    owned.refresh_from_db()
    restored = Category.objects.get(name=_TOPIC)
    assert restored.owner_id is None
    assert restored.id != owned.id
    linked = WordCategory.objects.filter(word__chinese=_LOVE, category=restored)
    assert linked.exists()


@pytest.mark.django_db(transaction=True)
def test_load_remaps_shared_category_ids_past_owned(tmp_path: Path) -> None:
    """Owned local category ids must not block restoring shared decks."""
    user = User.objects.create_user(
        username=_FLAGGER,
        email=_FLAGGER,
        password="secret",
    )
    word = Word.objects.create(chinese=_LOVE, pinyin=_PINYIN, english_basic="love")
    shared = Category.objects.create(name=_TOPIC)
    WordCategory.objects.create(word=word, category=shared)
    harness = Harness(tmp_path, database_url(_HOST))
    assert run_dump(harness).returncode == 0
    owned = _occupy_shared_id(user, shared.id)
    assert owned.id == shared.id
    assert run_load(harness, _CONFIRM).returncode == 0
    _assert_remapped(owned)
