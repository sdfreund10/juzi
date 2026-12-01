"""Build a dump → download → diverge → load story for roundtrip tests."""

from __future__ import annotations

import gzip
from pathlib import Path
from types import SimpleNamespace

from django.db import connection

from api.models import Category, UserWord, Word
from api.tests.catalog.commands import run_download, run_dump, run_load
from api.tests.catalog.constants import _CONFIRM, _HOST
from api.tests.catalog.harness import Harness, database_url
from api.tests.catalog.seed import seed


def exchange(story: SimpleNamespace) -> None:
    dumped = run_dump(story.harness)
    assert dumped.returncode == 0, dumped.stderr
    story.harness.publish_http(story.harness.catalog())
    story.harness.catalog().unlink()
    downloaded = run_download(story.harness)
    story.runs = (dumped, downloaded)
    raw = story.harness.catalog().read_bytes()
    story.sql = gzip.decompress(raw).decode()


def add_local(story: SimpleNamespace) -> None:
    local_word = Word.objects.create(chinese="本地", pinyin="běn dì", english_basic="local")
    Category.objects.create(name="Local only")
    UserWord.objects.create(user=story.user, word=local_word)


def rewind(sequence: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT setval(%s::regclass, 1, false)", [sequence])


def rewind_ids() -> None:
    rewind("api_word_id_seq")
    rewind("api_category_id_seq")


def diverge(story: SimpleNamespace) -> None:
    add_local(story)
    rewind_ids()


def clear_owned_categories() -> None:
    """Load refuses owned decks; clear them after dump proves they are excluded."""
    Category.objects.filter(owner__isnull=False).delete()


def roundtrip(tmp_path: Path) -> SimpleNamespace:
    story = SimpleNamespace()
    seed(story)
    story.harness = Harness(tmp_path, database_url(_HOST))
    exchange(story)
    diverge(story)
    clear_owned_categories()
    story.loaded = run_load(story.harness, _CONFIRM)
    story.runs = (*story.runs, story.loaded)
    return story
