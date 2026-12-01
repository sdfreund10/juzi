from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.models import UserWord, Word
from api.tests.helpers.scheduling_support import _login

User = get_user_model()


@pytest.mark.django_db
def test_rate_endpoint_happy_path(
    client: APIClient,
    user: User,
    words: dict[str, Word],
) -> None:
    today = timezone.localdate()
    UserWord.objects.create(
        user=user,
        word=words["novice"],
        easy_streak=0,
        easy_count=0,
        due_on=today,
    )
    headers = _login(client, user)
    response = client.post(
        reverse("ratings-create"),
        {
            "word_id": words["novice"].id,
            "grade": "easy",
            "last_practiced_at": timezone.now().isoformat(),
        },
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["user_word"]["word_id"] == words["novice"].id
    assert body["user_word"]["easy_streak"] == 1
    assert body["user_word"]["easy_count"] == 1


@pytest.mark.django_db
def test_rate_endpoint_missing_row(
    client: APIClient,
    user: User,
    words: dict[str, Word],
) -> None:
    headers = _login(client, user)
    response = client.post(
        reverse("ratings-create"),
        {
            "word_id": words["novice"].id,
            "grade": "hard",
            "last_practiced_at": timezone.now().isoformat(),
        },
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"detail": "Word progress not found."}
