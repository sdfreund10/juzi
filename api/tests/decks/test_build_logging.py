from __future__ import annotations

import logging
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import (
    KEY,
    STEP_LINE,
    patch_axis_unit,
    post_deck,
    store_axis_unit,
    tea_prompt_body,
)
from api.tests.helpers.deck_asserts import (
    assert_created,
    assert_no_categories,
    assert_service_unavailable,
    deck_log_lines,
)
from api.tests.helpers.deck_http import chat_response
from api.tests.helpers.deck_side_effects import embeddings_then_timeout
from api.tests.helpers.words import create_word

User = get_user_model()


def _step_names(messages: list[str]) -> list[str]:
    steps = [message for message in messages if STEP_LINE.fullmatch(message)]
    return [message.removeprefix("deck ").rsplit(" ", 1)[0] for message in steps]


def _assert_no_prompt_leak(messages: list[str]) -> None:
    assert "You choose vocabulary cards" not in "\n".join(messages)


@pytest.mark.django_db
@KEY
def test_deck_build_logs_each_step_duration(
    client: APIClient,
    alice: User,
    caplog: pytest.LogCaptureFixture,
) -> None:
    word = create_word()
    store_axis_unit(word)
    _, http = patch_axis_unit(chat_response([word.id]))
    with caplog.at_level(logging.INFO, logger="api.services.deck"), http:
        response = post_deck(client, login(client, alice, "s3cret-alice"), tea_prompt_body())

    assert_created(response)
    messages = deck_log_lines(caplog)
    assert _step_names(messages) == [
        "prompt embed",
        "vector search",
        "model pick",
        "save",
    ]
    assert "deck prompt: tea" in messages
    assert f"deck candidates: {word.id}" in messages
    assert f"deck returned: name=Parents ids={word.id}" in messages
    _assert_no_prompt_leak(messages)


@pytest.mark.django_db
@KEY
def test_a_failed_step_logs_its_duration_and_later_steps_do_not_run(
    client: APIClient,
    alice: User,
    caplog: pytest.LogCaptureFixture,
) -> None:
    word = create_word()
    store_axis_unit(word)
    calls: list[str] = []
    with (
        caplog.at_level(logging.INFO, logger="api.services.deck"),
        patch(
            "api.services.openrouter.client.requests.post",
            side_effect=lambda url, **kwargs: embeddings_then_timeout(url, calls),
        ),
    ):
        response = post_deck(client, login(client, alice, "s3cret-alice"), tea_prompt_body())

    assert_service_unavailable(response)
    messages = deck_log_lines(caplog)
    assert _step_names(messages) == [
        "prompt embed",
        "vector search",
        "model pick failed",
    ]
    assert "deck prompt: tea" in messages
    assert f"deck candidates: {word.id}" in messages
    assert not any(message.startswith("deck returned:") for message in messages)
    _assert_no_prompt_leak(messages)
    assert_no_categories()
