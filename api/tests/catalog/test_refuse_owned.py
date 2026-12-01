"""Load refuses when owned categories already exist."""

from __future__ import annotations

from pathlib import Path

import pytest

from api.models import Category, Word
from api.tests.catalog import constants as catalog_constants
from api.tests.catalog.commands import run_dump, run_load
from api.tests.catalog.harness import Harness, database_url


@pytest.mark.django_db(transaction=True)
def test_load_refuses_owned_categories(tmp_path: Path) -> None:
    user = catalog_constants.User.objects.create_user(
        username=catalog_constants._FLAGGER,
        email=catalog_constants._FLAGGER,
        password="secret",
    )
    Word.objects.create(
        chinese=catalog_constants._LOVE,
        pinyin=catalog_constants._PINYIN,
        english_basic="love",
    )
    Category.objects.create(name=catalog_constants._TOPIC)
    harness = Harness(tmp_path, database_url(catalog_constants._HOST))
    assert run_dump(harness).returncode == 0
    Category.objects.create(name=catalog_constants._PRIVATE, owner=user)
    outcome = run_load(harness, catalog_constants._CONFIRM)
    assert outcome.returncode == 1
    assert catalog_constants._OWNED in outcome.stderr
    assert Word.objects.filter(chinese=catalog_constants._LOVE).exists()
