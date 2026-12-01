from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Category, Word
from api.tests.helpers.study_support import _csrf_headers, _login

User = get_user_model()


@pytest.mark.django_db
def test_create_session_excludes_archived_words(
    client: APIClient,
    user: User,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    seeded_words["novice"].archived_at = timezone.now()
    seeded_words["novice"].save(update_fields=["archived_at"])
    headers = _login(client, user)

    response = client.post(
        reverse("sessions-create"),
        {"category_id": topic_food.id, "difficulties": ["novice"]},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_create_session_requires_authentication(client: APIClient, topic_food: Category) -> None:
    headers = _csrf_headers(client)
    response = client.post(
        reverse("sessions-create"),
        {"category_id": topic_food.id, "difficulties": ["novice"]},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
