"""JSON-schema wrapping and chat JSON parsing for OpenRouter."""

from __future__ import annotations

import json
from typing import Any

_SCHEMA_TYPE = "type"
_SCHEMA_STRING = "string"
_SCHEMA_DESCRIPTION = "description"


def _string_property(description: str) -> dict[str, str]:
    return {
        _SCHEMA_TYPE: _SCHEMA_STRING,
        _SCHEMA_DESCRIPTION: description,
    }


# JSON-schema fragment; kept as a plain dict for ``{**spec}`` copies.
EXAMPLE_SENTENCE_PROPERTIES = {  # noqa: WPS407
    "traditional": _string_property("The example sentence in traditional Chinese."),
    "simplified": _string_property("The example sentence in simplified Chinese."),
    "pinyin": _string_property("The example sentence in pinyin."),
    "english": _string_property("The translation of the example sentence in English."),
}


def strict_json_schema(name: str, schema: dict[str, Any]) -> dict[str, Any]:
    return {
        _SCHEMA_TYPE: "json_schema",
        "json_schema": {
            "name": name,
            "strict": True,
            "schema": schema,
        },
    }


def example_sentence_schema(*, nullable: bool = False) -> dict[str, Any]:
    properties = {}
    for key, spec in EXAMPLE_SENTENCE_PROPERTIES.items():
        if nullable:
            properties[key] = {**spec, _SCHEMA_TYPE: [_SCHEMA_STRING, "null"]}
        else:
            properties[key] = spec
    return {
        _SCHEMA_TYPE: "object",
        _SCHEMA_DESCRIPTION: "An example sentence using the word",
        "properties": properties,
        "additionalProperties": False,
        "required": list(EXAMPLE_SENTENCE_PROPERTIES),
    }


def parse_chat_json(payload: dict[str, Any]) -> Any:
    return json.loads(payload["choices"][0]["message"]["content"])
