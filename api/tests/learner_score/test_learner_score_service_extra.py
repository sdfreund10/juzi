from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from api.models import LearnerScore
from api.services.learner_score import get_learner_score, record_completion
from api.tests.helpers.learner_score_decimals import TEN, TWENTY, ZERO

User = get_user_model()


@pytest.mark.django_db
def test_intermediate_and_expert_multipliers(user: User) -> None:
    mixed = record_completion(user=user, difficulties=["novice", "intermediate"], client_id="c1")
    assert mixed.row.score == Decimal("15")
    assert mixed.points == Decimal("15")

    LearnerScore.objects.all().delete()
    expert = record_completion(user=user, difficulties=["expert"], client_id="c2")
    assert expert.row.score == TWENTY
    assert expert.points == TWENTY


@pytest.mark.django_db
def test_read_writes_no_rows_and_decays_today(user: User) -> None:
    today = timezone.localdate()
    LearnerScore.objects.create(
        user=user,
        date=today - timedelta(days=1),
        starting_score=ZERO,
        score=TWENTY,
    )

    snapshot = get_learner_score(user=user, days=3)

    assert LearnerScore.objects.filter(user=user).count() == 1
    assert snapshot.score == Decimal("15")
    assert [point.date for point in snapshot.days] == [
        today - timedelta(days=2),
        today - timedelta(days=1),
        today,
    ]
    assert [point.score for point in snapshot.days] == [
        ZERO,
        TWENTY,
        Decimal("15"),
    ]


@pytest.mark.django_db
def test_read_quiet_day_between_rows(user: User) -> None:
    today = timezone.localdate()
    LearnerScore.objects.create(
        user=user,
        date=today - timedelta(days=2),
        starting_score=ZERO,
        score=TWENTY,
    )
    LearnerScore.objects.create(
        user=user,
        date=today,
        starting_score=TEN,
        score=TWENTY,
    )

    snapshot = get_learner_score(user=user, days=3)

    assert [point.score for point in snapshot.days] == [
        TWENTY,
        Decimal("15"),
        TWENTY,
    ]


@pytest.mark.django_db
def test_read_days_window_longer_than_default(user: User) -> None:
    today = timezone.localdate()
    LearnerScore.objects.create(
        user=user,
        date=today - timedelta(days=20),
        starting_score=ZERO,
        score=Decimal("100"),
    )

    snapshot = get_learner_score(user=user, days=21)

    assert len(snapshot.days) == 21
    assert snapshot.days[0].date == today - timedelta(days=20)
    assert snapshot.days[0].score == Decimal("100")
    assert snapshot.score == ZERO
