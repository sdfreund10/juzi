from __future__ import annotations

import logging
import re
from unittest.mock import patch

import pytest
from django.test import override_settings

from api.models import Word
from api.services.deck.pick import DeckUnavailable, select_ids
from api.services.openrouter import OpenRouterTimeout
from api.tests.helpers.deck_actions import patch_axis_unit
from api.tests.helpers.deck_asserts import deck_log_text
from api.tests.helpers.deck_http import chat_message, chat_response

SAMPLE = Word(id=7, chinese="茶", english_basic="tea")


def _assert_safe_pick_log(caplog, cost: str) -> None:
    logged = deck_log_text(caplog)
    assert re.search(rf"deck pick \d+\.\d{{3}}s cost={re.escape(cost)}", logged)
    assert "You choose vocabulary cards" not in logged
    assert "test-openrouter-key" not in logged


def _expected_cost(cost: str) -> float | None:
    if cost == "absent":
        return None
    return float(cost)


def _run_pick(chat, caplog):
    _, http = patch_axis_unit(chat)
    with (
        override_settings(OPENROUTER_API_KEY="test-openrouter-key", DECK_PICK_MODEL=""),
        caplog.at_level(logging.INFO, logger="api.services.deck"),
        http,
    ):
        return select_ids("tea", 20, [SAMPLE])


@pytest.mark.parametrize(
    ("usage", "cost"),
    [
        ({"cost": 0.000123, "prompt_tokens": 10}, "0.000123"),
        ({}, "absent"),
        (None, "absent"),
    ],
)
def test_deck_pick_logs_latency_and_openrouter_cost(
    usage: dict[str, object] | None,
    cost: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    chat = chat_response([7], name="Tea")
    if usage is not None:
        chat.json.return_value["usage"] = usage
    ids, _name, seconds, returned_cost = _run_pick(chat, caplog)
    assert ids == [7]
    assert seconds >= 0
    assert returned_cost == _expected_cost(cost)
    _assert_safe_pick_log(caplog, cost)


def test_a_bad_pick_response_raises_without_latency_or_cost(
    caplog: pytest.LogCaptureFixture,
) -> None:
    _provider, http = patch_axis_unit(chat_message("not-json"))
    with (
        override_settings(OPENROUTER_API_KEY="test-openrouter-key", DECK_PICK_MODEL=""),
        caplog.at_level(logging.INFO, logger="api.services.deck"),
        http,
        pytest.raises(DeckUnavailable),
    ):
        select_ids("tea", 20, [SAMPLE])

    assert "deck pick " not in deck_log_text(caplog)


def test_a_failed_deck_pick_logs_latency_without_a_cost(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with (
        override_settings(OPENROUTER_API_KEY="test-openrouter-key"),
        caplog.at_level(logging.INFO, logger="api.services.deck"),
        patch("api.services.deck.pick.post_json", side_effect=OpenRouterTimeout("timed out")),
        pytest.raises(DeckUnavailable),
    ):
        select_ids("tea", 20, [SAMPLE])

    logged = deck_log_text(caplog)
    assert re.search(r"deck pick failed \d+\.\d{3}s cost=absent", logged)
    assert "You choose vocabulary cards" not in logged
    assert "test-openrouter-key" not in logged
