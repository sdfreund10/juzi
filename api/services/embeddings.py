"""Catalog embeddings via OpenRouter."""

from __future__ import annotations

from django.utils import timezone

from api.models import Word, WordEmbedding
from api.services.embedding_response import EmbeddingFailed as EmbeddingFailed
from api.services.embedding_response import (
    embedding_failed,
    vectors_for_inputs,
)
from api.services.openrouter import OpenRouterError, post_json

EMBEDDING_MODEL = "openai/text-embedding-3-small"
EMBEDDINGS_URL = "https://openrouter.ai/api/v1/embeddings"
COMMAND_TIMEOUT = (10, 60)
ADMIN_TIMEOUT = (5, 20)

type EmbedTimeout = tuple[float, float]
type EmbeddingVector = list[float]

_SOURCE_LINES = (
    ("Chinese", "chinese"),
    ("Pinyin", "pinyin"),
    ("Meaning", "english_basic"),
    ("Example", "example_sentence_english"),
)


def embedding_source_text(word: Word) -> str:
    """Text that was, or should be, embedded for this word.

    Empty fields are left out. Category names are not included, so renaming a
    topic does not change the string.
    """
    lines = []
    for label, field_name in _SOURCE_LINES:
        value = getattr(word, field_name)
        if value:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def embedding_is_current(word: Word) -> bool:
    try:
        embedding = word.embedding
    except WordEmbedding.DoesNotExist:
        return False
    return (
        embedding.model_name == EMBEDDING_MODEL
        and embedding.source_text == embedding_source_text(word)
    )


def embed_texts(texts: list[str], *, timeout: EmbedTimeout) -> list[EmbeddingVector]:
    """Return one vector per text, in input order."""
    try:
        payload = _post_embeddings(texts, timeout)
    except OpenRouterError as exc:
        raise embedding_failed(exc) from exc
    return vectors_for_inputs(payload, len(texts))


def _post_embeddings(texts: list[str], timeout: EmbedTimeout) -> object:
    return post_json(
        EMBEDDINGS_URL,
        {"model": EMBEDDING_MODEL, "input": texts},
        timeout=timeout,
    )


def store_embeddings(words: list[Word], vectors: list[EmbeddingVector]) -> None:
    """Insert or replace the single embedding row for each word."""
    if len(words) != len(vectors):
        raise ValueError("Each word needs one vector.")
    updated_at = timezone.now()
    rows = [
        WordEmbedding(
            word=word,
            model_name=EMBEDDING_MODEL,
            source_text=embedding_source_text(word),
            vector=vector,
            updated_at=updated_at,
        )
        for word, vector in zip(words, vectors, strict=True)
    ]
    WordEmbedding.objects.bulk_create(
        rows,
        update_conflicts=True,
        unique_fields=["word"],
        update_fields=["model_name", "source_text", "vector", "updated_at"],
    )


def refresh_word_embedding(word: Word) -> None:
    """Embed one active word when its stored source text is missing or stale.

    Archived words are left untouched. Raises EmbeddingFailed when the provider
    call does not produce a vector; the caller keeps the word save.
    """
    if word.archived_at is not None or embedding_is_current(word):
        return
    vector = embed_texts([embedding_source_text(word)], timeout=ADMIN_TIMEOUT)[0]
    store_embeddings([word], [vector])
