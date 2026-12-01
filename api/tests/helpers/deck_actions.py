from __future__ import annotations

import re
from unittest.mock import Mock, patch

from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from api.models import Word, WordEmbedding
from api.services.embeddings import EMBEDDING_MODEL, embedding_source_text
from api.tests.helpers.deck_http import Provider
from api.tests.helpers.vectors import axis_unit_vector

KEY = override_settings(OPENROUTER_API_KEY="test-openrouter-key")
STEP_LINE = re.compile(r"^deck (prompt embed|vector search|model pick|save)( failed)? \d+\.\d{3}s$")


def tea_prompt_body() -> dict[str, object]:
    return {"prompt": "tea", "size": 20}


def store_embedding(word: Word, vector: list[float], **overrides: object) -> WordEmbedding:
    fields: dict[str, object] = {
        "word": word,
        "model_name": EMBEDDING_MODEL,
        "source_text": embedding_source_text(word),
        "vector": vector,
    }
    fields.update(overrides)
    return WordEmbedding.objects.create(**fields)


def store_axis_unit(word: Word, **overrides: object) -> WordEmbedding:
    return store_embedding(word, axis_unit_vector(), **overrides)


def patch_provider(query: list[float], chat: Mock):
    provider = Provider(query, chat)
    return provider, patch("api.services.openrouter.client.requests.post", side_effect=provider)


def patch_axis_unit(chat: Mock):
    return patch_provider(axis_unit_vector(), chat)


def post_deck(client: APIClient, headers: dict[str, str], body: dict) -> object:
    return client.post(reverse("decks-create"), body, format="json", **headers)
