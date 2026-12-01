"""Prompt, JSON schema, and response serializers for card review."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from api.models import Word
from api.services.openrouter import EXAMPLE_SENTENCE_PROPERTIES, strict_json_schema

REVIEW_MODEL = "anthropic/claude-sonnet-4.5"
VERDICTS = ("no_clear_issue", "issues_found", "remove", "needs_human_review")
DICTIONARY_FIELDS = ("chinese", "simplified", "pinyin")
SUGGESTION_FIELDS = (
    "english_basic",
    *(f"example_sentence_{key}" for key in EXAMPLE_SENTENCE_PROPERTIES),
)

REVIEW_PROMPT = (
    "You review vocabulary cards for an app to practice traditional Chinese as used in Taiwan.\n"
    "\n"
    "Each card has a word or phrase from the HSK dictionary in traditional Chinese,\n"
    "simplified Chinese, and pinyin. These dictionary fields are fixed: never suggest\n"
    "changes to them.\n"
    "Each card also has an English meaning and an example sentence in traditional\n"
    "Chinese, simplified Chinese, pinyin, and English. These fields can be changed.\n"
    "\n"
    "Review:\n"
    "- whether the English meaning is accurate and concise\n"
    "- whether the four example-sentence fields say the same thing\n"
    "- whether the example is natural traditional Chinese as used in Taiwan\n"
    "- whether any practice direction is ambiguous\n"
    "\n"
    'Use the "remove" verdict when the word or phrase itself is uncommon in Taiwan '
    "at the given HSK level\n"
    "Explain why in the findings and eave every suggestion null.\n"
    "\n"
    "Value brevity in your analysis.\n"
    "Use null in suggestions to keep the current value. Only suggest a replacement\n"
    "when you would change that field."
)

_SCHEMA_TYPE = "type"
_SCHEMA_STRING = "string"
_FINDING_ASPECT_MAX = 255
_FINDING_EXPLANATION_MAX = 2000


def _nullable_string(description: str) -> dict[str, Any]:
    return {_SCHEMA_TYPE: [_SCHEMA_STRING, "null"], "description": description}


def _suggestion_properties() -> dict[str, Any]:
    properties: dict[str, Any] = {
        "english_basic": _nullable_string("English gloss."),
    }
    for key, spec in EXAMPLE_SENTENCE_PROPERTIES.items():
        field_name = f"example_sentence_{key}"
        properties[field_name] = {**spec, _SCHEMA_TYPE: [_SCHEMA_STRING, "null"]}
    return properties


OUTPUT_SCHEMA = strict_json_schema(
    "card_review",
    {
        _SCHEMA_TYPE: "object",
        "properties": {
            "verdict": {
                _SCHEMA_TYPE: _SCHEMA_STRING,
                "enum": list(VERDICTS),
            },
            "findings": {
                _SCHEMA_TYPE: "array",
                "items": {
                    _SCHEMA_TYPE: "object",
                    "properties": {
                        "aspect": {_SCHEMA_TYPE: _SCHEMA_STRING},
                        "explanation": {_SCHEMA_TYPE: _SCHEMA_STRING},
                    },
                    "required": ["aspect", "explanation"],
                    "additionalProperties": False,
                },
            },
            "suggestions": {
                _SCHEMA_TYPE: "object",
                "properties": _suggestion_properties(),
                "required": list(SUGGESTION_FIELDS),
                "additionalProperties": False,
            },
        },
        "required": ["verdict", "findings", "suggestions"],
        "additionalProperties": False,
    },
)


class FindingSerializer(serializers.Serializer):
    aspect = serializers.CharField(max_length=_FINDING_ASPECT_MAX)
    explanation = serializers.CharField(max_length=_FINDING_EXPLANATION_MAX)


class SuggestionsSerializer(serializers.Serializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in SUGGESTION_FIELDS:
            self.fields[name] = serializers.CharField(
                max_length=Word._meta.get_field(name).max_length,
                allow_null=True,
                allow_blank=True,
            )


class CardReviewResponseSerializer(serializers.Serializer):
    verdict = serializers.ChoiceField(choices=VERDICTS)
    findings = FindingSerializer(many=True)
    suggestions = SuggestionsSerializer()
