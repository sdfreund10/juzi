from __future__ import annotations

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Category, UserWord, Word
from api.tests.helpers.study_support import _login, _make_user

User = get_user_model()


@pytest.mark.django_db
def test_categories_requires_authentication(client: APIClient) -> None:
    response = client.get(reverse("categories"))
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_categories_lists_topic_decks_only(
    client: APIClient,
    user: User,
    topic_food: Category,
    hsk_one: Category,
) -> None:
    headers = _login(client, user)
    response = client.get(reverse("categories"), **headers)

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == [
        {
            "id": topic_food.id,
            "name": topic_food.name,
            "novice_count": 0,
            "intermediate_count": 0,
            "advanced_count": 0,
            "expert_count": 0,
            "last_practiced_at": None,
            "public": True,
        }
    ]


@pytest.mark.django_db
def test_categories_includes_difficulty_counts(
    client: APIClient,
    user: User,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    other = _make_user(email="bob@example.com", password="s3cret-bob")
    UserWord.objects.create(
        user=other,
        word=seeded_words["novice"],
        last_practiced_at=timezone.now(),
    )
    headers = _login(client, user)
    response = client.get(reverse("categories"), **headers)

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == [
        {
            "id": topic_food.id,
            "name": topic_food.name,
            "novice_count": 1,
            "intermediate_count": 1,
            "advanced_count": 1,
            "expert_count": 1,
            "last_practiced_at": None,
            "public": True,
        }
    ]


@pytest.mark.django_db
def test_categories_includes_per_user_last_practiced_at(
    client: APIClient,
    user: User,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    other = _make_user(email="bob@example.com", password="s3cret-bob")
    practiced_at = timezone.now() - timedelta(hours=2)
    UserWord.objects.create(
        user=user,
        word=seeded_words["novice"],
        last_practiced_at=practiced_at,
    )
    UserWord.objects.create(
        user=user,
        word=seeded_words["advanced"],
        last_practiced_at=practiced_at - timedelta(days=1),
    )
    UserWord.objects.create(
        user=other,
        word=seeded_words["novice"],
        last_practiced_at=timezone.now(),
    )
    UserWord.objects.create(
        user=other,
        word=seeded_words["intermediate"],
        last_practiced_at=timezone.now(),
    )

    headers = _login(client, user)
    response = client.get(reverse("categories"), **headers)

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == [
        {
            "id": topic_food.id,
            "name": topic_food.name,
            "novice_count": 1,
            "intermediate_count": 1,
            "advanced_count": 1,
            "expert_count": 1,
            "last_practiced_at": practiced_at.isoformat(),
            "public": True,
        }
    ]


@pytest.mark.django_db
def test_categories_exclude_archived_words_from_counts_and_last_practiced(
    client: APIClient,
    user: User,
    topic_food: Category,
    seeded_words: dict[str, Word],
) -> None:
    practiced_at = timezone.now() - timedelta(hours=1)
    UserWord.objects.create(
        user=user,
        word=seeded_words["novice"],
        last_practiced_at=practiced_at,
    )
    seeded_words["novice"].archived_at = timezone.now()
    seeded_words["novice"].save(update_fields=["archived_at"])
    headers = _login(client, user)

    response = client.get(reverse("categories"), **headers)

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == [
        {
            "id": topic_food.id,
            "name": topic_food.name,
            "novice_count": 0,
            "intermediate_count": 1,
            "advanced_count": 1,
            "expert_count": 1,
            "last_practiced_at": None,
            "public": True,
        }
    ]
