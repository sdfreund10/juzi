from __future__ import annotations

from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.models import LearnerScore
from api.tests.helpers.learner_score_decimals import TEN, ZERO
from api.tests.helpers.learner_score_support import _login


def run_scoped_score_read(client: APIClient, user, other_user) -> None:
    today = timezone.localdate()
    LearnerScore.objects.create(user=user, date=today, starting_score=ZERO, score=TEN)
    LearnerScore.objects.create(
        user=other_user,
        date=today,
        starting_score=ZERO,
        score=Decimal("99"),
    )
    headers = _login(client, user, "s3cret-alice")
    response = client.get(reverse("learner-score"), **headers)
    _assert_scoped_body(response, today, user)


def _assert_scoped_body(response, today, user) -> None:
    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["score"] == 10.0
    last_day = body["days"][-1]
    assert last_day["date"] == today.isoformat()
    assert last_day["score"] == 10.0
    assert LearnerScore.objects.filter(user=user).count() == 1


def run_post_completion_creates_and_bumps(client: APIClient, user) -> None:
    headers = _login(client, user, "s3cret-alice")
    first = client.post(
        reverse("learner-score-completions"),
        {"difficulties": ["novice"], "client_id": "deck-1"},
        format="json",
        **headers,
    )
    _assert_first_completion(first)
    _assert_second_completion(client, headers, user)


def _assert_first_completion(first) -> None:
    assert first.status_code == status.HTTP_200_OK
    assert first.json() == {
        "date": timezone.localdate().isoformat(),
        "starting_score": 0.0,
        "score": 10.0,
        "points": 10.0,
        "client_id": "deck-1",
    }


def _assert_second_completion(client, headers, user) -> None:
    second = client.post(
        reverse("learner-score-completions"),
        {"difficulties": ["intermediate"], "client_id": "deck-2"},
        format="json",
        **headers,
    )
    assert second.status_code == status.HTTP_200_OK
    assert second.json()["score"] == 22.5
    assert second.json()["points"] == 12.5
    assert LearnerScore.objects.filter(user=user).count() == 1
