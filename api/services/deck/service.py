"""Orchestrate a private deck build and persist the category."""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from api.models import Category, WordCategory, WordEmbedding
from api.services.deck.pick import NAME_MAX_LENGTH, DeckUnavailable, choose_ids
from api.services.deck.rank import is_finite_vector, rank_words
from api.services.embeddings import EMBEDDING_MODEL, EmbeddingFailed, embed_texts

logger = logging.getLogger("api.services.deck")

PROMPT_EMBED_TIMEOUT = (2, 5)


class NoMatchingWords(Exception):
    """No retrieved id survived. Nothing was saved."""


def create_deck(*, user: AbstractBaseUser, prompt: str, size: int) -> Category:
    """Save a private category of catalog word ids for this prompt.

    ``prompt`` is the stripped situation sent to the embedding model. The
    stored title is the short English name from the same completion.
    """
    logger.info("deck prompt: %s", prompt)
    if not WordEmbedding.objects.filter(model_name=EMBEDDING_MODEL).exists():
        raise DeckUnavailable

    with _step("prompt embed"):
        query = _embed_prompt(prompt)

    with _step("vector search"):
        top_candidates = rank_words(query, size * 3)
    if not top_candidates:
        raise NoMatchingWords

    with _step("model pick"):
        chosen, name = choose_ids(prompt, size, top_candidates)
    if not chosen:
        raise NoMatchingWords

    with _step("save"):
        return _save_deck(user, name, chosen)


def _embed_prompt(prompt: str) -> list[float]:
    try:
        query = embed_texts([prompt], timeout=PROMPT_EMBED_TIMEOUT)[0]
    except EmbeddingFailed as exc:
        raise DeckUnavailable from exc
    if not is_finite_vector(query):
        raise DeckUnavailable
    return query


def _save_deck(user: AbstractBaseUser, name: str, word_ids: list[int]) -> Category:
    with transaction.atomic():
        category = Category.objects.create(
            name=_available_name(user, name),
            owner=user,
        )
        WordCategory.objects.bulk_create(
            [WordCategory(word_id=word_id, category=category) for word_id in word_ids]
        )
    return category


def _available_name(user: AbstractBaseUser, base: str) -> str:
    owned = Category.objects.filter(owner=user)
    if not owned.filter(name__iexact=base).exists():
        return base
    number = 2
    while True:
        suffix = f" {number}"
        trimmed = base[: NAME_MAX_LENGTH - len(suffix)]
        candidate = f"{trimmed}{suffix}"
        if not owned.filter(name__iexact=candidate).exists():
            return candidate
        number += 1


@contextmanager
def _step(name: str) -> Iterator[None]:
    """Log how long one deck-build step took, including when it fails."""
    started = time.perf_counter()
    try:
        yield
    except Exception:
        logger.info("deck %s failed %.3fs", name, time.perf_counter() - started)
        raise
    logger.info("deck %s %.3fs", name, time.perf_counter() - started)
