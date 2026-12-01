"""Assertions for restored catalog content after a roundtrip."""

from __future__ import annotations

from types import SimpleNamespace

from api.models import Word, WordEmbedding
from api.tests.catalog.constants import _FILL_LOVE, _FLAGGER, _LOVE, _PRIVATE
from api.tests.catalog.seed import vector


def assert_word(story: SimpleNamespace) -> None:
    restored = Word.objects.get(chinese=_LOVE)
    story.restored = restored
    assert restored.flagged_by_id is None
    assert restored.flag_reason == "other"
    assert restored.english_basic == story.english
    assert restored.example_sentence_traditional == "我愛你"
    assert restored.archived_at == story.archived


def assert_vector(story: SimpleNamespace) -> None:
    embedding = WordEmbedding.objects.get(word=story.restored)
    assert embedding.source_text == story.source
    assert embedding.updated_at == story.updated
    assert list(embedding.vector) == vector(_FILL_LOVE)


def assert_private(story: SimpleNamespace) -> None:
    assert _PRIVATE not in story.sql
    assert _FLAGGER not in story.sql
    assert "auth_user" not in story.sql
    assert "api_userword" not in story.sql
