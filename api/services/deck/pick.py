"""Ask the chat model which candidate ids belong in the deck."""

from __future__ import annotations

import json
import logging
import re
import time

from django.conf import settings
from rest_framework import serializers

from api.models import Word
from api.services.deck.prompt import id_list, pick_message, selection_prompt
from api.services.openrouter import (
    OPENROUTER_URL,
    OpenRouterError,
    parse_chat_json,
    post_json,
    strict_json_schema,
)

logger = logging.getLogger("api.services.deck")

DECK_PICK_MODEL = "openai/gpt-5.6-luna"
SELECTION_TIMEOUT = (3, 15)
NAME_MAX_LENGTH = 100

_SCHEMA_TYPE = "type"
_WHITESPACE = re.compile(r"\s+")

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


class DeckUnavailable(Exception):
    """The catalog or the provider could not produce a deck. Nothing was saved."""


class _PickSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=True)
    name = serializers.CharField(allow_blank=False, trim_whitespace=True)


class _PickResponse:
    """Parse and finish helpers for one chat completion body."""

    @classmethod
    def usage_cost(cls, payload: object | None) -> float | None:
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

    @classmethod
    def parse(cls, payload: object) -> tuple[list[int], str]:
        parsed = cls._chat_content(payload)
        if parsed is None:
            raise DeckUnavailable

        serializer = _PickSerializer(data=parsed)
        if not serializer.is_valid():
            raise DeckUnavailable
        name = cls._title(serializer.validated_data["name"])
        return serializer.validated_data["ids"], name

    @classmethod
    def finish(
        cls,
        payload: object,
        seconds: float,
    ) -> tuple[list[int], str, float, float | None]:
        cost = cls.usage_cost(payload)
        ids, name = cls.parse(payload)
        cost_label = "absent" if cost is None else f"{cost:.6f}"
        logger.info("deck pick %.3fs cost=%s", seconds, cost_label)
        logger.info("deck returned: name=%s ids=%s", name, id_list(ids))
        return ids, name, seconds, cost

    @classmethod
    def _title(cls, name: str) -> str:
        title = _WHITESPACE.sub(" ", name.strip())[:NAME_MAX_LENGTH]
        if not title:
            raise DeckUnavailable
        return title

    @classmethod
    def _chat_content(cls, payload: object) -> object | None:
        try:
            parsed = parse_chat_json(payload)
        except (ValueError, json.JSONDecodeError):
            return None
        except (KeyError, IndexError, TypeError):
            return None

        try:
            finish_reason = payload["choices"][0].get("finish_reason")
        except (KeyError, IndexError, TypeError):
            return None
        if finish_reason != "stop":
            return None
        return parsed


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


def select_ids(
    prompt: str,
    size: int,
    candidate_words: list[Word],
) -> tuple[list[int], str, float, float | None]:
    """Ids, deck name, pick seconds, and dollar cost. Cost is None when absent."""
    logger.info("deck candidates: %s", id_list(word.id for word in candidate_words))
    started = time.perf_counter()
    body = {
        "model": deck_chat_model(),
        "messages": [
            {"role": "system", "content": selection_prompt(size)},
            {"role": "user", "content": pick_message(prompt, candidate_words)},
        ],
        "response_format": SELECTION_SCHEMA,
        "provider": {"allow_fallbacks": False},
        "usage": {"include": True},
    }
    try:
        payload = post_json(OPENROUTER_URL, body, timeout=SELECTION_TIMEOUT)
    except OpenRouterError as exc:
        seconds = time.perf_counter() - started
        logger.info("deck pick failed %.3fs cost=absent", seconds)
        raise DeckUnavailable from exc
    return _PickResponse.finish(payload, time.perf_counter() - started)
