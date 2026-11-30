"""Ask the chat model which candidate ids belong in the deck."""

from __future__ import annotations

import logging
import time

from django.conf import settings

from api.models import Word
from api.services.deck_exceptions import DeckUnavailable
from api.services.deck_pick_parse import parse_pick
from api.services.deck_prompt import id_list, pick_message, selection_prompt
from api.services.openrouter import (
    OPENROUTER_URL,
    OpenRouterError,
    post_json,
    strict_json_schema,
)

# Keep pick logs on the decks logger so existing tests keep matching.
logger = logging.getLogger("api.services.decks")

DECK_PICK_MODEL = "openai/gpt-5.6-luna"
SELECTION_TIMEOUT = (3, 15)

_SCHEMA_TYPE = "type"

SELECTION_SCHEMA = strict_json_schema(
    "deck_pick",
    {
        _SCHEMA_TYPE: "object",
        "properties": {
            "ids": {
                _SCHEMA_TYPE: "array",
                "description": "Candidate ids to keep, most useful first.",
                "items": {_SCHEMA_TYPE: "integer"},
            },
            "name": {
                _SCHEMA_TYPE: "string",
                "description": "Short English title for the deck.",
            },
        },
        "required": ["ids", "name"],
        "additionalProperties": False,
    },
)


def choose_ids(
    prompt: str,
    size: int,
    candidate_words: list[Word],
) -> tuple[list[int], str]:
    allowed = {word.id for word in candidate_words}
    pick = select_ids(prompt, size, candidate_words)
    return saved_ids(pick[0], allowed, size), pick[1]


def saved_ids(picked: list[int], word_ids: set[int], size: int) -> list[int]:
    """Ids that would be stored: known, unique, and capped at ``size``.

    An id outside the candidate words fails the deck.
    """
    if any(word_id not in word_ids for word_id in picked):
        raise DeckUnavailable

    chosen: list[int] = []
    seen: set[int] = set()
    for word_id in picked:
        if word_id in seen:
            continue
        seen.add(word_id)
        chosen.append(word_id)
        if len(chosen) == size:
            break
    return chosen


def deck_chat_model() -> str:
    """Chat model for a deck pick. A blank setting keeps the product model."""
    configured = settings.DECK_PICK_MODEL.strip()
    return configured or DECK_PICK_MODEL


def usage_cost(payload: object | None) -> float | None:
    """Dollar cost from an OpenRouter body, or None when it has none."""
    if not isinstance(payload, dict):
        return None
    usage = payload.get("usage")
    if not isinstance(usage, dict):
        return None
    cost = usage.get("cost")
    if isinstance(cost, bool) or not isinstance(cost, int | float):
        return None
    return float(cost)


def select_ids(
    prompt: str,
    size: int,
    candidate_words: list[Word],
) -> tuple[list[int], str, float, float | None]:
    """Ids, deck name, pick seconds, and dollar cost. Cost is None when absent."""
    logger.info("deck candidates: %s", id_list(word.id for word in candidate_words))
    started = time.perf_counter()
    try:
        payload = post_json(
            OPENROUTER_URL,
            _pick_body(prompt, size, candidate_words),
            timeout=SELECTION_TIMEOUT,
        )
    except OpenRouterError as exc:
        seconds = time.perf_counter() - started
        logger.info("deck pick failed %.3fs cost=absent", seconds)
        raise DeckUnavailable from exc
    return _finish_pick(payload, time.perf_counter() - started)


def _pick_body(prompt: str, size: int, candidate_words: list[Word]) -> dict:
    return {
        "model": deck_chat_model(),
        "messages": [
            {"role": "system", "content": selection_prompt(size)},
            {"role": "user", "content": pick_message(prompt, candidate_words)},
        ],
        "response_format": SELECTION_SCHEMA,
        "provider": {"allow_fallbacks": False},
        "usage": {"include": True},
    }


def _finish_pick(
    payload: object,
    seconds: float,
) -> tuple[list[int], str, float, float | None]:
    cost = usage_cost(payload)
    ids, name = parse_pick(payload)
    cost_label = "absent" if cost is None else f"{cost:.6f}"
    logger.info("deck pick %.3fs cost=%s", seconds, cost_label)
    logger.info("deck returned: name=%s ids=%s", name, id_list(ids))
    return ids, name, seconds, cost
