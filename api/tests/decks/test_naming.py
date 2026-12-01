from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import KEY, patch_axis_unit, post_deck, store_axis_unit
from api.tests.helpers.deck_asserts import assert_created, first_chat_message
from api.tests.helpers.deck_http import chat_response
from api.tests.helpers.deck_naming_flow import run_long_title_case, run_suffix_visibility_case
from api.tests.helpers.words import create_word

User = get_user_model()


@pytest.mark.django_db
@KEY
def test_the_same_model_name_is_suffixed_for_one_learner_and_free_for_another(
    client: APIClient,
    alice: User,
) -> None:
    run_suffix_visibility_case(client, alice)


@pytest.mark.django_db
@KEY
def test_a_repeated_long_title_keeps_the_suffix_inside_limit(
    client: APIClient,
    alice: User,
) -> None:
    run_long_title_case(client, alice)


@pytest.mark.django_db
@KEY
def test_the_model_name_collapses_whitespace_and_embedding_uses_stripped_prompt(
    client: APIClient,
    alice: User,
) -> None:
    word = create_word()
    store_axis_unit(word)
    provider, http = patch_axis_unit(
        chat_response([word.id], name="  Visiting   the\nparents  "),
    )
    with http:
        response = post_deck(
            client,
            login(client, alice, "s3cret-alice"),
            {"prompt": "  meet   their\nparents  ", "size": 20},
        )

    assert_created(response)
    assert response.json()["name"] == "Visiting the parents"
    embed_input = provider.embed_calls[0]["json"]["input"]
    assert embed_input == ["meet   their\nparents"]
    assert first_chat_message(provider).startswith("meet   their\nparents\n")
