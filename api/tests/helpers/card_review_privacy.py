from __future__ import annotations

import json
from unittest.mock import patch

from django.contrib.auth.models import User

from api.models import Category, UserWord, WordCategory
from api.services.card_review import review_card, review_input
from api.tests.helpers.card_review_support_a import _word
from api.tests.helpers.card_review_support_b import (
    _openrouter_response,
    _review_payload,
)


def run_review_input_privacy() -> None:
    word = _seed_review_privacy_word()
    captured: dict[str, object] = {}
    with patch(
        "api.services.openrouter.client.requests.post",
        side_effect=lambda url, headers=None, json=None, timeout=None: (
            captured.__setitem__("json", json)
            or _openrouter_response(message_body=_review_payload())
        ),
    ):
        review_card(word)
    _assert_privacy_payload(captured, word)


def _seed_review_privacy_word():
    reporter = User.objects.create_user(
        "reporter@test.com",
        "reporter@test.com",
        "local-test-password",
    )
    learner = User.objects.create_user(
        "alice@test.com",
        "alice@test.com",
        "local-test-password",
    )
    word = _word(flagged_by=reporter)
    _attach_decks_and_progress(word, learner)
    return word


def _attach_decks_and_progress(word, learner) -> None:
    food = Category.objects.create(name="Food")
    travel = Category.objects.create(name="Travel")
    WordCategory.objects.create(word=word, category=travel)
    WordCategory.objects.create(word=word, category=food)
    UserWord.objects.create(user=learner, word=word, easy_streak=4, easy_count=6)


def _assert_privacy_payload(captured: dict, word) -> None:
    sent = json.dumps(captured["json"], ensure_ascii=False)
    assert "愛" in sent
    assert "Food" in sent
    assert "reporter@test.com" not in sent
    assert "alice@test.com" not in sent
    _assert_private_keys_absent(sent, word)


def _assert_private_keys_absent(sent: str, word) -> None:
    assert "flagged_by" not in sent
    assert "easy_streak" not in sent
    assert review_input(word)["decks"] == ["Food", "Travel"]
