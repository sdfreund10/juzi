from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Word
from api.services.scheduling import GRADE_EASY, UserWordNotFoundError, rate_user_word
from api.tests.helpers.scheduling_support import _csrf_headers

User = get_user_model()


def test_rate_missing_user_word_raises(user: User, words: dict[str, Word]) -> None:
    with pytest.raises(UserWordNotFoundError):
        rate_user_word(
            user=user,
            word_id=words["novice"].id,
            grade=GRADE_EASY,
        )


def test_rate_endpoint_requires_authentication(
    client: APIClient,
    words: dict[str, Word],
) -> None:
    headers = _csrf_headers(client)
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
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
