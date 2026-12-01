from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import patch_axis_unit, post_deck
from api.tests.helpers.deck_asserts import assert_created
from api.tests.helpers.deck_http import chat_response

User = get_user_model()


def build_named_deck(
    api: APIClient,
    user: User,
    *,
    password: str,
    prompt: str,
    word_id: int,
) -> dict:
    headers = login(api, user, password)
    provider, http = patch_axis_unit(chat_response([word_id], name="Talk to parents"))
    with http:
        response = post_deck(api, headers, {"prompt": prompt, "size": 20})
    assert_created(response)
    assert provider.embed_calls[0]["json"]["input"] == [prompt.strip()]
    return response.json()


def assert_alice_sees_decks(
    alice_ids: set[int], *, first_id: int, second_id: int, topic_id: int
) -> None:
    assert {first_id, second_id, topic_id} <= alice_ids


def assert_bob_sees_only_own(
    bob_ids: set[int], *, other_id: int, topic_id: int, hidden: set[int]
) -> None:
    assert {other_id, topic_id} <= bob_ids
    assert hidden.isdisjoint(bob_ids)
