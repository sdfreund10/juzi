"""Nearest-word lookup for a deck prompt embedding."""

from __future__ import annotations

import math

from django.db.models import BooleanField
from django.db.models.expressions import RawSQL
from pgvector.django import CosineDistance

from api.models import EMBEDDING_DIMENSIONS, Word, WordEmbedding
from api.services.embeddings import EMBEDDING_MODEL


def is_finite_vector(vector: list[float]) -> bool:
    if len(vector) != EMBEDDING_DIMENSIONS:
        return False
    return all(math.isfinite(value) for value in vector)


def rank_words(query: list[float], limit: int) -> list[Word]:
    """Nearest active words for this embedding model."""
    if not is_finite_vector(query) or not any(query):
        return []

    table = WordEmbedding._meta.db_table
    rows = (
        WordEmbedding.objects.filter(
            model_name=EMBEDDING_MODEL,
            word__archived_at__isnull=True,
        )
        .alias(
            nonzero=RawSQL(
                f'vector_norm("{table}"."vector") > 0',
                [],
                output_field=BooleanField(),
            ),
            distance=CosineDistance("vector", query),
        )
        .filter(nonzero=True)
        .order_by("distance", "word_id")
        .select_related("word")[:limit]
    )
    return [row.word for row in rows]
