"""OpenRouter category assignment for one prepped card."""

from __future__ import annotations

import json
import os
import time
from types import MappingProxyType
from typing import Any

import requests
from hsk_categories import STUDY_CATEGORIES

MODEL = "openai/gpt-6-luna"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_CATEGORY = "category"
DictAny = dict[str, Any]
CategoryResult = tuple[str, DictAny]

SYSTEM_PROMPT = (
    "You are assigning a Chinese vocabulary card to one shared study category.\n"
    "Choose the single best-fitting category from the allowed enum. Categories are\n"
    "shared across HSK levels, so choose by the word's meaning and practical use,\n"
    "not by its HSK level. Use the English meaning and example sentence as context."
)


class CategoryParseError(Exception):
    """OpenRouter payload did not contain a usable category string."""


def _category_schema() -> MappingProxyType:
    schema = {
        "type": "json_schema",
        "json_schema": {
            "name": "card_category",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    KEY_CATEGORY: {
                        "type": "string",
                        "enum": list(STUDY_CATEGORIES),
                    }
                },
                "required": [KEY_CATEGORY],
                "additionalProperties": False,
            },
        },
    }
    return MappingProxyType(schema)


def _message_body(payload: DictAny) -> str:
    try:
        return payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise CategoryParseError from exc


def _parse_category(payload: DictAny) -> str:
    try:
        parsed = json.loads(_message_body(payload))
    except (CategoryParseError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Unexpected OpenRouter response: {payload}") from exc
    try:
        return parsed[KEY_CATEGORY]
    except (KeyError, TypeError) as exc:
        raise RuntimeError(f"Unexpected OpenRouter response: {payload}") from exc


def _card_context(card: DictAny) -> DictAny:
    return {
        "traditional": card.get("chinese"),
        "meaning": card.get("english_basic"),
        "example_sentence": card.get("example_sentence_simplified"),
    }


def _post_category(card: DictAny) -> tuple[DictAny, float]:
    started = time.perf_counter()
    response = requests.post(
        OPENROUTER_CHAT_URL,
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(_card_context(card), ensure_ascii=False)},
            ],
            "response_format": dict(_category_schema()),
            "reasoning": {"effort": "low", "exclude": True},
            "usage": {"include": True},
        },
        timeout=(10, 120),
    )
    latency_ms = round((time.perf_counter() - started) * 1000, 1)
    response.raise_for_status()
    return response.json(), latency_ms


def categorize_card(card: DictAny) -> CategoryResult:
    """Return the selected category and request metrics for one card."""
    payload, latency_ms = _post_category(card)
    category = _parse_category(payload)
    if category not in STUDY_CATEGORIES:
        raise ValueError(f"Model returned an invalid category: {category!r}")
    usage = payload.get("usage") or {}
    return category, {"latency_ms": latency_ms, "cost": usage.get("cost")}
