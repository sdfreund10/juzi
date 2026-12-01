from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import KEY
from api.tests.helpers.deck_failure_support import assert_empty_head

User = get_user_model()


@pytest.mark.django_db
@KEY
def test_an_empty_head_does_not_call_the_chat_model(client: APIClient, alice: User) -> None:
    assert_empty_head(client, login(client, alice, "s3cret-alice"))
