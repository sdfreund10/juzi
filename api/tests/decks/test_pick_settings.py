from __future__ import annotations

import pytest
from django.test import override_settings

from api.models import Word
from api.services.deck.pick import DECK_PICK_MODEL, select_ids
from api.tests.helpers.deck_actions import patch_axis_unit
from api.tests.helpers.deck_http import chat_response

SAMPLE = Word(id=7, chinese="茶", english_basic="tea")


def _pick_with(chat, *, model_setting: str):
    provider, http = patch_axis_unit(chat)
    settings = override_settings(
        OPENROUTER_API_KEY="test-openrouter-key",
        DECK_PICK_MODEL=model_setting,
    )
    with settings, http:
        picked = select_ids("tea", 20, [SAMPLE])
    return provider, picked[0], picked[1]


@pytest.mark.parametrize(
    ("configured", "expected"),
    [
        ("other/deck-model", "other/deck-model"),
        ("", DECK_PICK_MODEL),
        ("   ", DECK_PICK_MODEL),
        ("  other/deck-model  ", "other/deck-model"),
    ],
)
def test_deck_pick_model_setting(configured: str, expected: str) -> None:
    provider, ids, name = _pick_with(
        chat_response([7], name="Tea", model=expected),
        model_setting=configured,
    )
    assert provider.chat_calls[0]["json"]["model"] == expected
    assert ids == [7]
    assert name == "Tea"


def test_a_different_returned_model_still_keeps_the_pick() -> None:
    provider, ids, name = _pick_with(
        chat_response([7], name="Tea", model="other/resolved-model"),
        model_setting="",
    )
    assert provider.chat_calls[0]["json"]["model"] == DECK_PICK_MODEL
    assert ids == [7]
    assert name == "Tea"


def test_deck_pick_asks_openrouter_to_include_usage() -> None:
    provider, http = patch_axis_unit(chat_response([7], name="Tea"))
    with override_settings(OPENROUTER_API_KEY="test-openrouter-key"), http:
        select_ids("tea", 20, [SAMPLE])
    assert provider.chat_calls[0]["json"]["usage"] == {"include": True}
