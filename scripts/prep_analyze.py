"""OpenRouter analysis for one HSK card during prep."""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from typing import Any

import requests
from hsk_categories import STUDY_CATEGORIES
from prep_card_model import (
    KEY_CATEGORY,
    KEY_CHINESE,
    KEY_EXCLUDE,
    KEY_HSK,
    KEY_PINYIN,
    KEY_SIMPLIFIED,
    Card,
    format_word,
)

from api.services.openrouter import (
    OPENROUTER_URL,
    example_sentence_schema,
    parse_chat_json,
    strict_json_schema,
)

MODEL = "openai/gpt-6-luna"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

KEY_TYPE = "type"
TYPE_OBJECT = "object"
TYPE_STRING = "string"
TYPE_BOOLEAN = "boolean"
DictAny = dict[str, Any]
AnalysisPair = tuple[DictAny, DictAny]

ANALYSIS_PROMPT = """
You are a Chinese tutor helping prepare flash cards for a student learning Chinese in Taiwan.
You will be given a Chinese word with basic information from the HSK curriculum.

Your goal is to analyze the word and provide information to help the student learn vocabulary and
understand what matters most for achieving proficiency.

## GUIDELINES
**Meaning**
Meaning should be as concise as possible to convey the meaning of a word.
Favor the provided HSK meaning and only add details if necessary.

**Example Sentence**
The example sentence should use words at the same level or easier than the given word.
Try to use the provided HSK level as a guide for what words to use.
All variants of the example sentence should be equivalent.

**Category**
Choose the single best-fitting topical study category from the allowed enum.
Categories are shared across HSK levels; do not include the HSK level in the category.
Use "Medical Chinese" for vocabulary about symptoms, diagnosis, treatment, and medical care.

**should_exclude**
Some words are given an alternative definition by the HSK curriculum that are not
actually useful for a learner trying to achieve proficiency. Slang or archaic uses
of a word should be excluded from the deck.
Consider the provided HSK level and decide if the word is actually useful for a
learner at that stage.
They may still be included in other categories.
"""


class AnalysisParseError(Exception):
    """OpenRouter JSON payload could not be parsed into analysis fields."""


def _output_schema() -> DictAny:
    return strict_json_schema(
        "card_data",
        {
            KEY_TYPE: TYPE_OBJECT,
            "properties": {
                "meaning": {
                    KEY_TYPE: TYPE_STRING,
                    "description": "Meaning of the word or phrase in English",
                },
                "example_sentence": example_sentence_schema(),
                KEY_CATEGORY: {
                    KEY_TYPE: TYPE_STRING,
                    "description": "The primary study category for this card.",
                    "enum": list(STUDY_CATEGORIES),
                },
                KEY_EXCLUDE: {
                    KEY_TYPE: TYPE_BOOLEAN,
                    "description": (
                        "Whether the word should be excluded or recategorized from the "
                        "provided HSK category."
                    ),
                },
            },
            "required": ["meaning", "example_sentence", KEY_CATEGORY, KEY_EXCLUDE],
            "additionalProperties": False,
        },
    )


def _metrics_from_payload(card: Card, payload: DictAny, latency_ms: float) -> DictAny:
    usage = payload.get("usage") or {}
    return {
        "ts": datetime.now(UTC).isoformat(),
        KEY_HSK: card[KEY_HSK],
        KEY_SIMPLIFIED: card[KEY_SIMPLIFIED],
        KEY_CHINESE: card[KEY_CHINESE],
        KEY_PINYIN: card[KEY_PINYIN],
        "model": payload.get("model") or MODEL,
        "generation_id": payload.get("id"),
        "latency_ms": latency_ms,
        "cost": usage.get("cost"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
    }


def _parse_analysis(payload: DictAny) -> DictAny:
    try:
        return parse_chat_json(payload)
    except (KeyError, IndexError, TypeError) as exc:
        raise AnalysisParseError from exc
    except json.JSONDecodeError as exc:
        raise AnalysisParseError from exc


def _request_payload(card: Card) -> DictAny:
    return {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": ANALYSIS_PROMPT},
            {"role": "user", "content": format_word(card)},
        ],
        "response_format": _output_schema(),
        "reasoning": {"effort": "low", KEY_EXCLUDE: True},
        "usage": {"include": True},
    }


def _complete_analysis(card: Card, payload: DictAny, latency_ms: float) -> AnalysisPair:
    try:
        analysis = _parse_analysis(payload)
    except AnalysisParseError as exc:
        raise RuntimeError(f"Unexpected OpenRouter response: {payload}") from exc
    category = analysis.get(KEY_CATEGORY)
    if category not in STUDY_CATEGORIES:
        raise ValueError(f"Model returned an invalid category: {category!r}")
    return analysis, _metrics_from_payload(card, payload, latency_ms)


def analyze_card(card: Card) -> AnalysisPair:
    """Return (analysis, metrics) for one card."""
    int(card[KEY_HSK])
    started = time.perf_counter()
    response = requests.post(
        url=OPENROUTER_URL,
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
        json=_request_payload(card),
        timeout=(10, 120),
    )
    latency_ms = round((time.perf_counter() - started) * 1000, 1)
    response.raise_for_status()
    return _complete_analysis(card, response.json(), latency_ms)
