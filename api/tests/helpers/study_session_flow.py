from __future__ import annotations

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Category, Word
from api.tests.helpers.study_session_asserts import (
    assert_advanced_card,
    assert_novice_card,
    assert_session_word_ids,
)
from api.tests.helpers.study_support import _login


def assert_filtered_difficulty_session(
    client: APIClient,
    user,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    headers = _login(client, user)
    response = client.post(
        reverse("sessions-create"),
        {"category_id": topic_food.id, "difficulties": ["novice", "advanced"]},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    _assert_session_meta(body, topic_food)
    assert_session_word_ids(body, seeded_words)
    assert_novice_card(body, seeded_words)
    assert_advanced_card(body, seeded_words)


def _assert_session_meta(body: dict, topic_food: Category) -> None:
    assert body["category"] == {"id": topic_food.id, "name": topic_food.name}
    assert "novice_count" not in body["category"]
    assert body["difficulties"] == ["novice", "advanced"]
    assert body["total"] == 2
