"""Seed shared catalog rows for dump/load tests."""

from __future__ import annotations

from itertools import repeat
from types import SimpleNamespace

from django.utils import timezone

from api.models import (
    EMBEDDING_DIMENSIONS,
    Category,
    UserWord,
    Word,
    WordCategory,
    WordEmbedding,
)
from api.tests.catalog import constants as catalog_constants


def vector(fill: float) -> list[float]:
    return list(repeat(fill, EMBEDDING_DIMENSIONS))


def flagged_word(story: SimpleNamespace) -> Word:
    return Word.objects.create(
        chinese=catalog_constants._LOVE,
        simplified="爱",
        pinyin=catalog_constants._PINYIN,
        english_basic=story.english,
        hsk_level=1,
        example_sentence_traditional="我愛你",
        example_sentence_english="I love you.",
        flagged_by=story.user,
        flag_reason="other",
        archived_at=story.archived,
    )


def store_embedding(word: Word, source: str, fill: float) -> None:
    WordEmbedding.objects.create(
        word=word,
        model_name="openai/text-embedding-3-small",
        source_text=source,
        vector=vector(fill),
    )


def attach(story: SimpleNamespace) -> None:
    shared = Category.objects.create(name=catalog_constants._TOPIC)
    owned = Category.objects.create(
        name=catalog_constants._PRIVATE,
        owner=story.user,
    )
    WordCategory.objects.create(word=story.word, category=shared)
    WordCategory.objects.create(word=story.private, category=owned)
    UserWord.objects.create(user=story.user, word=story.word)
    story.word.refresh_from_db()
    story.archived = story.word.archived_at
    story.updated = story.word.embedding.updated_at


def seed(story: SimpleNamespace) -> None:
    story.user = catalog_constants.User.objects.create_user(
        username=catalog_constants._FLAGGER,
        email=catalog_constants._FLAGGER,
        password="secret",
    )
    story.english = catalog_constants._SPECIAL_ENGLISH
    story.source = catalog_constants._SPECIAL_SOURCE
    story.archived = timezone.now()
    story.word = flagged_word(story)
    store_embedding(story.word, story.source, catalog_constants._FILL_LOVE)
    story.private = Word.objects.create(
        chinese=catalog_constants._TEA,
        pinyin="chá",
        english_basic="tea",
    )
    attach(story)
