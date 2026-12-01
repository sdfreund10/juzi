from __future__ import annotations

from unittest.mock import patch

from django.utils import timezone

from api.services.embeddings import EMBEDDINGS_URL
from api.services.openrouter import OPENROUTER_URL
from api.tests.helpers.deck_actions import (
    patch_axis_unit,
    post_deck,
    store_axis_unit,
    tea_prompt_body,
)
from api.tests.helpers.deck_asserts import assert_no_categories, assert_service_unavailable
from api.tests.helpers.deck_bad_chats import bad_chat
from api.tests.helpers.deck_side_effects import embeddings_then_timeout, only_embeddings
from api.tests.helpers.deck_status import assert_unavailable_detail, assert_unprocessable
from api.tests.helpers.vectors import vector_at
from api.tests.helpers.words import create_word


def post_with_side_effect(client, headers, side_effect):
    with patch("api.services.openrouter.client.requests.post", side_effect=side_effect):
        return post_deck(client, headers, tea_prompt_body())


def assert_bad_selection(client, user, kind: str, headers) -> None:
    store_axis_unit(create_word())
    _, http = patch_axis_unit(bad_chat(kind))
    with http:
        response = post_deck(client, headers, tea_prompt_body())
    assert_service_unavailable(response)
    assert_no_categories()


def assert_selection_timeout(client, headers) -> None:
    store_axis_unit(create_word())
    calls: list[str] = []
    response = post_with_side_effect(
        client, headers, lambda url, **kwargs: embeddings_then_timeout(url, calls)
    )
    assert_unavailable_detail(response)
    assert calls == [EMBEDDINGS_URL, OPENROUTER_URL]
    assert_no_categories()


def assert_empty_head(client, headers) -> None:
    archived = create_word()
    archived.archived_at = timezone.now()
    archived.save(update_fields=["archived_at"])
    store_axis_unit(archived)
    calls: list[str] = []
    response = post_with_side_effect(
        client, headers, lambda url, **kwargs: only_embeddings(url, calls)
    )
    assert_unprocessable(response)
    assert response.json() == {"detail": "No matching words."}
    assert calls == [EMBEDDINGS_URL]
    assert_no_categories()
    calls.clear()
    zero_query = post_with_side_effect(
        client,
        headers,
        lambda url, **kwargs: only_embeddings(url, calls, vector_at(0, 0.0)),
    )
    assert_unprocessable(zero_query)
    assert calls == [EMBEDDINGS_URL]
