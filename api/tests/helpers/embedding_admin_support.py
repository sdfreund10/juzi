from unittest.mock import Mock

from django.contrib.auth.models import User
from django.test import Client, override_settings

from api.models import EMBEDDING_DIMENSIONS, Word

KEY = override_settings(OPENROUTER_API_KEY="test-openrouter-key")


def _vector(fill: float) -> list[float]:
    return [fill for _ in range(EMBEDDING_DIMENSIONS)]


def _word(**overrides: object) -> Word:
    fields: dict[str, object] = {
        "chinese": "愛",
        "simplified": "爱",
        "pinyin": "ài",
        "english_basic": "to love",
        "hsk_level": 1,
        "example_sentence_english": "I love you.",
    }
    fields.update(overrides)
    return Word.objects.create(**fields)


def _form(word: Word, **overrides: object) -> dict[str, object]:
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


def _client() -> Client:
    client = Client()
    client.force_login(
        User.objects.create_superuser("admin@test.com", "admin@test.com", "local-test-password")
    )
    return client


def _embedding_response(fill: float = 0.75) -> Mock:
    response = Mock()
    response.status_code = 200
    response.json.return_value = {"data": [{"index": 0, "embedding": _vector(fill)}]}
    return response
