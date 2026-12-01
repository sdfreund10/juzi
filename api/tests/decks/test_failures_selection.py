from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import KEY
from api.tests.helpers.deck_bad_chats import BAD_CHAT_KINDS
from api.tests.helpers.deck_failure_support import assert_bad_selection, assert_selection_timeout

User = get_user_model()


@pytest.mark.django_db
@KEY
@pytest.mark.parametrize("kind", BAD_CHAT_KINDS)
def test_a_bad_selection_response_saves_nothing(
    client: APIClient,
    alice: User,
    kind: str,
) -> None:
    headers = login(client, alice, "s3cret-alice")
    assert_bad_selection(client, alice, kind, headers)


@pytest.mark.django_db
@KEY
def test_selection_timeout_saves_nothing(client: APIClient, alice: User) -> None:
    assert_selection_timeout(client, login(client, alice, "s3cret-alice"))
