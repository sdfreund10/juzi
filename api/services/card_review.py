"""Read-only OpenRouter review of a saved vocabulary card."""

from __future__ import annotations

import json
from typing import Any

from api.models import Word
from api.services.card_review_schema import (
    DICTIONARY_FIELDS,
    OUTPUT_SCHEMA,
    REVIEW_MODEL,
    REVIEW_PROMPT,
    SUGGESTION_FIELDS,
    CardReviewResponseSerializer,
)
from api.services.openrouter import (
    OPENROUTER_URL,
    OpenRouterError,
    OpenRouterKeyMissing,
    OpenRouterResponseInvalid,
    OpenRouterTimeout,
    parse_chat_json,
    post_json,
)

REVIEW_TIMEOUT = (5, 20)


class CardReviewFailed(Exception):
    """The review provider did not return a usable result."""


def review_input(word: Word) -> dict[str, Any]:
    return {
        **{name: getattr(word, name) for name in (*DICTIONARY_FIELDS, *SUGGESTION_FIELDS)},
        "hsk_level": word.hsk_level,
        "decks": list(word.categories.order_by("name").values_list("name", flat=True)),
    }


def review_card(word: Word) -> dict[str, Any]:
    """Read-only review of a saved word. Never writes."""
    try:
        payload = _request_review(word)
    except OpenRouterError as exc:
        raise _review_failed(exc) from exc
    return _parse_review(payload)


def _request_review(word: Word) -> object:
    return post_json(
        OPENROUTER_URL,
        {
            "model": REVIEW_MODEL,
            "messages": [
                {"role": "system", "content": REVIEW_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(review_input(word), ensure_ascii=False),
                },
            ],
            "response_format": OUTPUT_SCHEMA,
            "provider": {"allow_fallbacks": False},
        },
        timeout=REVIEW_TIMEOUT,
    )


_INVALID_REVIEW = "The review response was invalid."


def _parse_review(payload: object) -> dict[str, Any]:
    parsed = _chat_content(payload)
    if parsed is None:
        raise CardReviewFailed(_INVALID_REVIEW)

    if not isinstance(payload, dict) or payload.get("model") != REVIEW_MODEL:
        raise CardReviewFailed("The review used a different model than configured.")

    serializer = CardReviewResponseSerializer(data=parsed)
    if not serializer.is_valid():
        raise CardReviewFailed(_INVALID_REVIEW)
    return serializer.validated_data


def _chat_content(payload: object) -> object | None:
    try:
        return parse_chat_json(payload)
    except (ValueError, json.JSONDecodeError):
        return None
    except (KeyError, IndexError, TypeError):
        return None


def _review_failed(exc: OpenRouterError) -> CardReviewFailed:
    if isinstance(exc, OpenRouterKeyMissing):
        return CardReviewFailed("Card review is not configured.")
    if isinstance(exc, OpenRouterTimeout):
        return CardReviewFailed("The review request timed out.")
    if isinstance(exc, OpenRouterResponseInvalid):
        return CardReviewFailed("The review response was invalid.")
    return CardReviewFailed("The review provider returned an error.")
