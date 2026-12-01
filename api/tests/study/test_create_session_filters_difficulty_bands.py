from __future__ import annotations

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Category, UserWord, Word
from api.tests.helpers.study_session_flow import assert_filtered_difficulty_session
from api.tests.helpers.study_support import _login

User = get_user_model()


def test_create_session_filters_difficulty_bands(
    client: APIClient,
    user: User,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    assert_filtered_difficulty_session(client, user, topic_food, seeded_words)


def test_create_session_returns_full_matching_set(
    client: APIClient,
    user: User,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    headers = _login(client, user)
    response = client.post(
        reverse("sessions-create"),
        {
            "category_id": topic_food.id,
            "difficulties": ["novice", "intermediate", "advanced", "expert"],
        },
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["total"] == 4
    assert len(body["cards"]) == 4


def test_create_session_excludes_future_due_words(
    client: APIClient,
    user: User,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    tomorrow = timezone.localdate() + timedelta(days=1)
    UserWord.objects.create(
        user=user,
        word=seeded_words["novice"],
        due_on=tomorrow,
    )
    headers = _login(client, user)
    response = client.post(
        reverse("sessions-create"),
        {"category_id": topic_food.id, "difficulties": ["novice"]},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"detail": "No cards match."}


def test_create_session_empty_when_no_words(
    client: APIClient,
    user: User,
    topic_food: Category,
) -> None:
    headers = _login(client, user)
    response = client.post(
        reverse("sessions-create"),
        {"category_id": topic_food.id, "difficulties": ["novice"]},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"detail": "No cards match."}


def test_create_session_rejects_unknown_difficulty(
    client: APIClient,
    user: User,
    topic_food: Category,
) -> None:
    headers = _login(client, user)
    response = client.post(
        reverse("sessions-create"),
        {"category_id": topic_food.id, "difficulties": ["beginner"]},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
