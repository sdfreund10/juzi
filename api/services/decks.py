"""Build a private deck from a prompt and stored word embeddings.

The embedding pipeline fills ``WordEmbedding.vector``. This module reads those
rows, embeds the prompt, and asks Postgres for the nearest words.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

from django.contrib.auth.models import AbstractBaseUser

from api.models import Category, WordEmbedding
from api.services.deck_exceptions import DeckUnavailable, NoMatchingWords
from api.services.deck_pick import choose_ids
from api.services.deck_rank import is_finite_vector, rank_words
from api.services.deck_save import save_deck
from api.services.embeddings import EMBEDDING_MODEL, EmbeddingFailed, embed_texts

logger = logging.getLogger(__name__)

PROMPT_EMBED_TIMEOUT = (2, 5)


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
        return save_deck(user, name, chosen)


def _embed_prompt(prompt: str) -> list[float]:
    try:
        query = embed_texts([prompt], timeout=PROMPT_EMBED_TIMEOUT)[0]
    except EmbeddingFailed as exc:
        raise DeckUnavailable from exc
    if not is_finite_vector(query):
        raise DeckUnavailable
    return query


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
