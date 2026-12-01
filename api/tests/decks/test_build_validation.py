from __future__ import annotations

from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient

from api.tests.helpers.auth import csrf_headers, login
from api.tests.helpers.deck_actions import KEY, post_deck, tea_prompt_body
from api.tests.helpers.deck_asserts import assert_no_categories

User = get_user_model()

INVALID_BODIES = (
    {"prompt": "   ", "size": 20},
    {"prompt": "tea", "size": 19},
    {"prompt": "tea", "size": 81},
    {"size": 20},
    {"prompt": "tea"},
)


@pytest.mark.django_db
def test_build_deck_requires_authentication(client: APIClient) -> None:
    headers = csrf_headers(client)
    response = post_deck(client, headers, tea_prompt_body())
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert_no_categories()


@pytest.mark.django_db
@KEY
def test_build_deck_rejects_blank_prompt_or_size_outside_range(
    client: APIClient,
    alice: User,
) -> None:
    headers = login(client, alice, "s3cret-alice")
    with patch("api.services.openrouter.client.requests.post") as mocked:
        for body in INVALID_BODIES:
            response = post_deck(client, headers, body)
            assert response.status_code == status.HTTP_400_BAD_REQUEST
        mocked.assert_not_called()
    assert_no_categories()
