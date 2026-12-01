from __future__ import annotations

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import LearnerScore
from api.tests.helpers.learner_score_decimals import TEN
from api.tests.helpers.learner_score_flows import (
    run_post_completion_creates_and_bumps,
    run_scoped_score_read,
)
from api.tests.helpers.learner_score_support import _login

User = get_user_model()


def test_get_learner_score_is_scoped_to_user(
    client: APIClient, user: User, other_user: User
) -> None:
    run_scoped_score_read(client, user, other_user)


def test_post_completion_creates_and_bumps(client: APIClient, user: User) -> None:
    run_post_completion_creates_and_bumps(client, user)


def test_post_completion_is_idempotent_for_client_id(client: APIClient, user: User) -> None:
    headers = _login(client, user, "s3cret-alice")
    body = {"difficulties": ["novice"], "client_id": "same-deck"}

    first = client.post(reverse("learner-score-completions"), body, format="json", **headers)
    second = client.post(reverse("learner-score-completions"), body, format="json", **headers)

    assert first.status_code == status.HTTP_200_OK
    assert second.status_code == status.HTTP_200_OK
    assert second.json()["score"] == 10.0
    assert second.json()["points"] == 10.0
    assert LearnerScore.objects.get(user=user).score == TEN
