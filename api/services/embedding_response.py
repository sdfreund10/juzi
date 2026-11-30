"""Parse OpenRouter embedding payloads and map provider errors."""

from __future__ import annotations

from typing import Any

from api.services.openrouter import (
    OpenRouterError,
    OpenRouterKeyMissing,
    OpenRouterResponseInvalid,
    OpenRouterTimeout,
)


class EmbeddingFailed(Exception):
    """The provider did not return a usable vector."""


_INVALID_RESPONSE = "The embedding response was invalid."


def embedding_failed(exc: OpenRouterError) -> EmbeddingFailed:
    if isinstance(exc, OpenRouterKeyMissing):
        message = "OPENROUTER_API_KEY is not set."
    elif isinstance(exc, OpenRouterTimeout):
        message = "The embedding request timed out."
    elif isinstance(exc, OpenRouterResponseInvalid):
        message = _INVALID_RESPONSE
    else:
        message = "The embedding provider returned an error."
    return EmbeddingFailed(message)


def vectors_for_inputs(payload: Any, count: int) -> list[list[float]]:
    """Pair each input with the vector OpenAI returned for that index.

    The vector itself is stored as sent. A missing index is a broken response,
    because the batch could not be matched back to the words.
    """
    try:
        rows = payload["data"]
    except (KeyError, TypeError) as exc:
        raise EmbeddingFailed(_INVALID_RESPONSE) from exc

    try:
        by_index = {row["index"]: row["embedding"] for row in rows}
    except (KeyError, TypeError) as exc:
        raise EmbeddingFailed(_INVALID_RESPONSE) from exc
    try:
        return [by_index[index] for index in range(count)]
    except KeyError as exc:
        raise EmbeddingFailed(_INVALID_RESPONSE) from exc
