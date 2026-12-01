from __future__ import annotations

from api.models import EMBEDDING_DIMENSIONS


def filled_vector(fill: float) -> list[float]:
    return [fill for _ in range(EMBEDDING_DIMENSIONS)]


def vector_at(index: int, value: float) -> list[float]:
    vector = filled_vector(0.0)
    vector[index] = value
    return vector


def axis_unit_vector() -> list[float]:
    return vector_at(0, 1.0)
