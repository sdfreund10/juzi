from __future__ import annotations

from unittest.mock import Mock

from django.contrib.auth.models import User
from django.test import Client, override_settings

from api.models import Word
from api.tests.helpers.vectors import filled_vector
from api.tests.helpers.words import create_love_word

KEY = override_settings(OPENROUTER_API_KEY="test-openrouter-key")


def embedding_vectors_response(vectors: list[list[float]], *, reverse: bool = False) -> Mock:
    response = Mock()
    response.status_code = 200
    entries = [{"index": index, "embedding": vector} for index, vector in enumerate(vectors)]
    if reverse:
        entries.reverse()
    response.json.return_value = {"data": entries}
    return response


def single_embedding_response(fill: float = 0.75) -> Mock:
    response = Mock()
    response.status_code = 200
    response.json.return_value = {
        "data": [{"index": 0, "embedding": filled_vector(fill)}],
    }
    return response


def word_admin_form(word: Word, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "chinese": word.chinese,
        "simplified": word.simplified,
        "pinyin": word.pinyin,
        "english_basic": word.english_basic,
        "hsk_level": word.hsk_level,
        "example_sentence_traditional": word.example_sentence_traditional,
        "example_sentence_simplified": word.example_sentence_simplified,
        "example_sentence_pinyin": word.example_sentence_pinyin,
        "example_sentence_english": word.example_sentence_english,
    }
    payload.update(overrides)
    return payload


def admin_client() -> Client:
    client = Client()
    client.force_login(
        User.objects.create_superuser("admin@test.com", "admin@test.com", "local-test-password")
    )
    return client


# re-export convenience
create_embed_word = create_love_word
