"""Dump, download, and load restore the shared catalog."""

from __future__ import annotations

from pathlib import Path

import pytest

from api.tests.catalog.assert_commands import assert_commands, assert_loaded
from api.tests.catalog.assert_content import assert_private, assert_vector, assert_word
from api.tests.catalog.assert_decks import assert_decks, assert_ids, assert_links
from api.tests.catalog.roundtrip_flow import roundtrip


@pytest.mark.django_db(transaction=True)
def test_catalog_roundtrip(tmp_path: Path) -> None:
    story = roundtrip(tmp_path)
    assert_commands(story)
    assert_loaded(story)
    assert_private(story)
    assert_word(story)
    assert_vector(story)
    assert_decks(story)
    assert_links(story)
    assert_ids(story)
