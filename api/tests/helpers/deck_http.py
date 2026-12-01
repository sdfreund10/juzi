from __future__ import annotations

import json
from unittest.mock import Mock

from api.services.deck.pick import DECK_PICK_MODEL
from api.services.embeddings import EMBEDDINGS_URL
from api.services.openrouter import OPENROUTER_URL
from api.tests.helpers.vectors import axis_unit_vector


def embedding_response(vector: list[float], *, status_code: int = 200) -> Mock:
    response = Mock()
    response.status_code = status_code
    response.json.return_value = {"data": [{"index": 0, "embedding": vector}]}
    return response


def chat_response(
    ids: list[int],
    *,
    name: str = "Parents",
    model: str = DECK_PICK_MODEL,
) -> Mock:
    return chat_message(
        json.dumps({"ids": ids, "name": name}),
        model=model,
    )


def chat_message(
    message_body: object,
    *,
    model: str = DECK_PICK_MODEL,
    finish_reason: str = "stop",
    status_code: int = 200,
) -> Mock:
    response = Mock()
    response.status_code = status_code
    response.json.return_value = {
        "model": model,
        "choices": [{"finish_reason": finish_reason, "message": {"content": message_body}}],
    }
    return response


def chat_payload(payload: object, *, status_code: int = 200) -> Mock:
    response = Mock()
    response.status_code = status_code
    response.json.return_value = payload
    return response


class Provider:
    """One stand-in for ``requests.post``."""

    def __init__(self, query: list[float], chat: Mock) -> None:
        self.query = query
        self.chat = chat
        self.embed_calls: list[dict[str, object]] = []
        self.chat_calls: list[dict[str, object]] = []

    def __call__(self, url: str, headers=None, json=None, timeout=None):
        if url == EMBEDDINGS_URL:
            self.embed_calls.append({"url": url, "json": json, "timeout": timeout})
            return embedding_response(self.query)
        if url == OPENROUTER_URL:
            self.chat_calls.append({"url": url, "json": json, "timeout": timeout})
            return self.chat
        raise AssertionError(f"unexpected URL {url}")
