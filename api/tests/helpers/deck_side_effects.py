from __future__ import annotations

import math

import requests

from api.services.embeddings import EMBEDDINGS_URL
from api.tests.helpers.deck_http import embedding_response
from api.tests.helpers.vectors import axis_unit_vector, vector_at


def only_embeddings(url: str, calls: list[str], vector: list[float] | None = None):
    calls.append(url)
    if url == EMBEDDINGS_URL:
        return embedding_response(vector or axis_unit_vector())
    raise AssertionError(url)


def embeddings_then_timeout(url: str, calls: list[str]):
    calls.append(url)
    if url == EMBEDDINGS_URL:
        return embedding_response(axis_unit_vector())
    raise requests.Timeout("slow")


def fail_embed(url: str, calls: list[str]):
    calls.append(url)
    if url == EMBEDDINGS_URL:
        return embedding_response(axis_unit_vector(), status_code=500)
    raise AssertionError(url)


def infinite_embed(url: str, calls: list[str]):
    calls.append(url)
    if url == EMBEDDINGS_URL:
        return embedding_response(vector_at(0, math.inf))
    raise AssertionError(url)


def timeout_only(url: str, calls: list[str]):
    calls.append(url)
    raise requests.Timeout("slow")
