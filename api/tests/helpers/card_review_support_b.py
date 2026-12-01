import json
from unittest.mock import Mock

from django.contrib.auth.models import User
from django.test import Client
from django.urls import reverse

from api.models import Word
from api.services.card_review import (
    REVIEW_MODEL,
)
from api.tests.helpers.card_review_support_a import _null_suggestions


def _review_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "verdict": "issues_found",
        "findings": [
            {
                "aspect": "meaning",
                "explanation": "Gloss is too broad.",
            }
        ],
        "suggestions": _null_suggestions(english_basic="to love (a person)"),
    }
    payload.update(overrides)
    return payload


def _openrouter_response(
    *,
    message_body: object | None = None,
    model: str = REVIEW_MODEL,
    status_code: int = 200,
    raw_json: object | None = None,
) -> Mock:
    response = Mock()
    response.status_code = status_code
    if raw_json is not None:
        response.json.return_value = raw_json
        return response
    if isinstance(message_body, (dict, list)):
        message = json.dumps(message_body)
    else:
        message = message_body
    response.json.return_value = {
        "model": model,
        "choices": [{"message": {"content": message}}],
    }
    return response


def _word_state(word: Word) -> dict[str, object]:
    word.refresh_from_db()
    return {
        "chinese": word.chinese,
        "simplified": word.simplified,
        "pinyin": word.pinyin,
        "english_basic": word.english_basic,
        "hsk_level": word.hsk_level,
        "example_sentence_traditional": word.example_sentence_traditional,
        "example_sentence_simplified": word.example_sentence_simplified,
        "example_sentence_pinyin": word.example_sentence_pinyin,
        "example_sentence_english": word.example_sentence_english,
        "flagged_by_id": word.flagged_by_id,
        "flag_reason": word.flag_reason,
        "archived_at": word.archived_at,
        "category_ids": list(word.categories.order_by("id").values_list("id", flat=True)),
    }


def _change_url(word: Word) -> str:
    return reverse("admin:api_word_change", args=[word.pk])


def _client_for(user: User) -> Client:
    client = Client()
    client.force_login(user)
    return client
