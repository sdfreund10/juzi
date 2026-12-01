from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import LearnerScore
from api.tests.helpers.learner_score_support import _login

User = get_user_model()


@pytest.mark.django_db
def test_post_completion_rejects_unknown_difficulty(client: APIClient, user: User) -> None:
    headers = _login(client, user, "s3cret-alice")
    response = client.post(
        reverse("learner-score-completions"),
        {"difficulties": ["legendary"], "client_id": "x"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert LearnerScore.objects.filter(user=user).count() == 0
