from __future__ import annotations

from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import KEY, post_deck, store_axis_unit, tea_prompt_body
from api.tests.helpers.deck_asserts import assert_no_categories
from api.tests.helpers.deck_side_effects import fail_embed, infinite_embed, timeout_only
from api.tests.helpers.deck_status import assert_unavailable_detail
from api.tests.helpers.words import create_word

User = get_user_model()


def _post_with_side_effect(client, headers, side_effect):
    with patch("api.services.openrouter.client.requests.post", side_effect=side_effect):
        return post_deck(client, headers, tea_prompt_body())


def _assert_embed_only_failure(client, headers, side_effect) -> None:
    calls: list[str] = []
    response = _post_with_side_effect(
        client, headers, lambda url, **kwargs: side_effect(url, calls)
    )
    assert_unavailable_detail(response)
    assert len(calls) == 1


@pytest.mark.django_db
@KEY
def test_missing_catalog_saves_nothing(client: APIClient, alice: User) -> None:
    headers = login(client, alice, "s3cret-alice")
    with patch("api.services.openrouter.client.requests.post") as mocked:
        missing = post_deck(client, headers, tea_prompt_body())
        mocked.assert_not_called()
    assert_unavailable_detail(missing)


@pytest.mark.django_db
@KEY
def test_missing_api_key_saves_nothing(client: APIClient, alice: User) -> None:
    headers = login(client, alice, "s3cret-alice")
    store_axis_unit(create_word())
    with (
        override_settings(OPENROUTER_API_KEY=""),
        patch("api.services.openrouter.client.requests.post") as mocked,
    ):
        no_key = post_deck(client, headers, tea_prompt_body())
        mocked.assert_not_called()
    assert_unavailable_detail(no_key)


@pytest.mark.django_db
@KEY
def test_provider_embed_failures_save_nothing(client: APIClient, alice: User) -> None:
    headers = login(client, alice, "s3cret-alice")
    store_axis_unit(create_word())
    _assert_embed_only_failure(client, headers, timeout_only)
    _assert_embed_only_failure(client, headers, fail_embed)
    _assert_embed_only_failure(client, headers, infinite_embed)
    assert_no_categories()
