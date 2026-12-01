"""Load refuses to write without an explicit yes."""

from __future__ import annotations

from pathlib import Path

import pytest

from api.models import Word
from api.tests.catalog.commands import run_load
from api.tests.catalog.constants import (
    _ANSWERS,
    _CONFIRM,
    _HOST,
    _KEEP,
    _KEEP_EN,
    _KEEP_PINYIN,
    _STOPPED,
)
from api.tests.catalog.harness import Harness, database_url, gzip_line


def _keep_word() -> None:
    Word.objects.create(chinese=_KEEP, pinyin=_KEEP_PINYIN, english_basic=_KEEP_EN)


def _kept() -> bool:
    return Word.objects.filter(chinese=_KEEP).exists()


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("answer", _ANSWERS)
def test_load_stops_without_yes(tmp_path: Path, answer: str | None) -> None:
    _keep_word()
    harness = Harness(tmp_path, database_url(_HOST))
    harness.catalog().write_bytes(gzip_line("-- empty"))
    if answer is None:
        harness.close_stdin = True
    outcome = run_load(harness, answer)
    assert outcome.returncode == 1
    assert _STOPPED in outcome.stderr
    assert _kept()


@pytest.mark.django_db(transaction=True)
def test_bad_sql_rolls_back(tmp_path: Path) -> None:
    _keep_word()
    harness = Harness(tmp_path, database_url(_HOST))
    harness.catalog().write_bytes(gzip_line("NOT SQL AT ALL;"))
    outcome = run_load(harness, _CONFIRM)
    assert outcome.returncode != 0
    assert _kept()
