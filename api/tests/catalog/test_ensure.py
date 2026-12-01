"""Cloud/boot ensure skips or restores based on embeddings and catalog URL."""

from __future__ import annotations

from pathlib import Path

import pytest

from api.models import Word, WordEmbedding
from api.tests.catalog import constants as catalog_constants
from api.tests.catalog.commands import run_dump
from api.tests.catalog.harness import Harness, database_url
from api.tests.catalog.seed import store_embedding, vector


def _run_ensure(harness: Harness) -> object:
    return harness.invoke(["ensure", catalog_constants._OUTPUT, str(harness.catalog())], "")


@pytest.mark.django_db(transaction=True)
def test_ensure_skips_when_embeddings_exist(tmp_path: Path) -> None:
    word = Word.objects.create(
        chinese=catalog_constants._LOVE,
        pinyin=catalog_constants._PINYIN,
        english_basic="love",
    )
    store_embedding(word, catalog_constants._SPECIAL_SOURCE, catalog_constants._FILL_LOVE)
    harness = Harness(tmp_path, database_url(catalog_constants._HOST))
    outcome = _run_ensure(harness)
    assert outcome.returncode == 0, outcome.stderr
    assert "already present" in outcome.stdout
    assert WordEmbedding.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_ensure_skips_when_catalog_url_unset(tmp_path: Path) -> None:
    harness = Harness(tmp_path, database_url(catalog_constants._HOST))
    harness.catalog_url = ""
    outcome = _run_ensure(harness)
    assert outcome.returncode == 0, outcome.stderr
    assert "unset" in outcome.stdout
    assert Word.objects.count() == 0


@pytest.mark.django_db(transaction=True)
def test_ensure_loads_when_embeddings_missing(tmp_path: Path) -> None:
    word = Word.objects.create(
        chinese=catalog_constants._LOVE,
        pinyin=catalog_constants._PINYIN,
        english_basic="love",
    )
    store_embedding(word, catalog_constants._SPECIAL_SOURCE, catalog_constants._FILL_LOVE)
    harness = Harness(tmp_path, database_url(catalog_constants._HOST))
    assert run_dump(harness).returncode == 0
    WordEmbedding.objects.all().delete()
    Word.objects.all().delete()
    harness.publish_http(harness.catalog())
    harness.catalog().unlink()
    outcome = _run_ensure(harness)
    assert outcome.returncode == 0, outcome.stderr
    assert "Catalog loaded" in outcome.stdout
    assert Word.objects.filter(chinese=catalog_constants._LOVE).exists()
    assert list(WordEmbedding.objects.get().vector) == vector(catalog_constants._FILL_LOVE)
