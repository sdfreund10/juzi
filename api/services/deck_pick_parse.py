"""Validate the deck-pick chat response."""

from __future__ import annotations

import json
import re

from rest_framework import serializers

from api.services.deck_exceptions import DeckUnavailable
from api.services.deck_save import NAME_MAX_LENGTH
from api.services.openrouter import parse_chat_json

_WHITESPACE = re.compile(r"\s+")


class PickSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=True)
    name = serializers.CharField(allow_blank=False, trim_whitespace=True)


def deck_title(name: str) -> str:
    title = _WHITESPACE.sub(" ", name.strip())[:NAME_MAX_LENGTH]
    if not title:
        raise DeckUnavailable
    return title


def parse_pick(payload: object) -> tuple[list[int], str]:
    parsed = _chat_content(payload)
    if parsed is None:
        raise DeckUnavailable

    serializer = PickSerializer(data=parsed)
    if not serializer.is_valid():
        raise DeckUnavailable
    name = deck_title(serializer.validated_data["name"])
    return serializer.validated_data["ids"], name


def _chat_content(payload: object) -> object | None:
    try:
        parsed = parse_chat_json(payload)
    except (ValueError, json.JSONDecodeError):
        return None
    except (KeyError, IndexError, TypeError):
        return None

    finish_reason = _finish_reason(payload)
    if finish_reason != "stop":
        return None
    return parsed


def _finish_reason(payload: object) -> object | None:
    try:
        return payload["choices"][0].get("finish_reason")
    except (KeyError, IndexError, TypeError):
        return None
