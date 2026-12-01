from __future__ import annotations

from unittest.mock import Mock

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import patch_axis_unit, post_deck
from api.tests.helpers.deck_http import Provider

User = get_user_model()


def post_deck_with_chat(
    client: APIClient,
    user: User,
    chat: Mock,
    *,
    prompt: str,
    size: int = 20,
) -> tuple[Provider, object]:
    provider, http = patch_axis_unit(chat)
    with http:
        response = post_deck(
            client,
            login(client, user, "s3cret-alice"),
            {"prompt": prompt, "size": size},
        )
    return provider, response
