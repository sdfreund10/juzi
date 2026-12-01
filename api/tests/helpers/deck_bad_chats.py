from __future__ import annotations

import json
from collections.abc import Callable
from unittest.mock import Mock

from api.tests.helpers.deck_http import chat_message, chat_payload, chat_response

BAD_CHAT_KINDS = (
    "length",
    "missing_name",
    "blank_name",
    "not_json",
    "http_error",
    "empty_payload",
    "empty_choices",
    "null_message",
)


def _builders() -> dict[str, Callable[[], Mock]]:
    return {
        "length": lambda: chat_message(
            json.dumps({"ids": [1], "name": "x"}),
            finish_reason="length",
        ),
        "missing_name": lambda: chat_message(json.dumps({"ids": [1]})),
        "blank_name": lambda: chat_response([1], name="   "),
        "not_json": lambda: chat_message("not-json"),
        "http_error": lambda: chat_message(
            json.dumps({"ids": [1], "name": "x"}),
            status_code=500,
        ),
        "empty_payload": lambda: chat_payload({}),
        "empty_choices": lambda: chat_payload({"choices": []}),
        "null_message": lambda: chat_payload(
            {"choices": [{"finish_reason": "stop", "message": None}]},
        ),
    }


def bad_chat(kind: str) -> Mock:
    return _builders()[kind]()
