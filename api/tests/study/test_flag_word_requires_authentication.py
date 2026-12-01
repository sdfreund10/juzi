from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Word
from api.tests.helpers.study_support import _csrf_headers, _login, _make_user

User = get_user_model()


@pytest.mark.django_db
def test_flag_word_requires_authentication(
    client: APIClient,
    seeded_words: dict[str, Word],
) -> None:
    headers = _csrf_headers(client)
    response = client.post(
        reverse("word-flags-create"),
        {"word_id": seeded_words["novice"].id, "reason": "wrong_deck"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_flag_word_sets_flagged_by_and_reason(
    client: APIClient,
    user: User,
    seeded_words: dict[str, Word],
) -> None:
    word = seeded_words["novice"]
    headers = _login(client, user)
    response = client.post(
        reverse("word-flags-create"),
        {"word_id": word.id, "reason": "bad_translation"},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_200_OK
    word.refresh_from_db()
    assert word.flagged_by_id == user.id
    assert word.flag_reason == Word.FlagReason.BAD_TRANSLATION


@pytest.mark.django_db
def test_flag_word_keeps_first_reporter_and_reason(
    client: APIClient,
    user: User,
    seeded_words: dict[str, Word],
) -> None:
    word = seeded_words["novice"]
    first = user
    second = _make_user(email="bob@example.com", password="s3cret-bob")

    headers = _login(client, first)
    assert (
        client.post(
            reverse("word-flags-create"),
            {"word_id": word.id, "reason": "wrong_deck"},
            format="json",
            **headers,
        ).status_code
        == status.HTTP_200_OK
    )

    headers = _login(client, second, password="s3cret-bob")
    response = client.post(
        reverse("word-flags-create"),
        {"word_id": word.id, "reason": "other"},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_200_OK
    word.refresh_from_db()
    assert word.flagged_by_id == first.id
    assert word.flag_reason == Word.FlagReason.WRONG_DECK


@pytest.mark.django_db
def test_flag_word_rejects_invalid_reason(
    client: APIClient,
    user: User,
    seeded_words: dict[str, Word],
) -> None:
    word = seeded_words["novice"]
    headers = _login(client, user)
    response = client.post(
        reverse("word-flags-create"),
        {"word_id": word.id, "reason": "typo"},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    word.refresh_from_db()
    assert word.flagged_by_id is None
    assert word.flag_reason == ""


@pytest.mark.django_db
def test_flag_word_missing_word(
    client: APIClient,
    user: User,
) -> None:
    headers = _login(client, user)
    response = client.post(
        reverse("word-flags-create"),
        {"word_id": 999_999, "reason": "other"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"detail": "Word not found."}
