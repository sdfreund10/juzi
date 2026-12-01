from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.models import LearnerScore
from api.services.learner_score import get_learner_score
from api.tests.helpers.learner_score_decimals import TEN, ZERO

User = get_user_model()


def test_read_decays_from_row_before_window(user: User) -> None:
    today = timezone.localdate()
    LearnerScore.objects.create(
        user=user,
        date=today - timedelta(days=5),
        starting_score=ZERO,
        score=Decimal("30"),
    )
    LearnerScore.objects.create(
        user=user,
        date=today - timedelta(days=10),
        starting_score=ZERO,
        score=Decimal("100"),
    )

    snapshot = get_learner_score(user=user, days=3)

    assert [point.score for point in snapshot.days] == [
        Decimal("15"),
        TEN,
        Decimal("5"),
    ]
    assert snapshot.score == Decimal("5")


def test_get_learner_score_requires_auth(client: APIClient) -> None:
    response = client.get(reverse("learner-score"))
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
