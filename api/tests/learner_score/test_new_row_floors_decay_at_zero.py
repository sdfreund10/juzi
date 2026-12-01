from __future__ import annotations

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from api.models import LearnerScore
from api.services.learner_score import record_completion
from api.tests.helpers.learner_score_decimals import TEN, TWENTY, ZERO
from api.tests.helpers.learner_score_row_asserts import (
    assert_decay_from_yesterday,
    assert_first_novice_scores,
    assert_first_novice_side_effects,
    assert_same_day_bump,
)

User = get_user_model()


@pytest.mark.django_db
def test_first_novice_completion_creates_row(user: User) -> None:
    completion = record_completion(user=user, difficulties=["novice"], client_id="c1")
    assert_first_novice_scores(completion)
    assert_first_novice_side_effects(completion, user)


@pytest.mark.django_db
def test_same_day_second_completion_bumps_score(user: User) -> None:
    record_completion(user=user, difficulties=["novice"], client_id="c1")
    completion = record_completion(user=user, difficulties=["novice"], client_id="c2")
    assert_same_day_bump(completion, user)


@pytest.mark.django_db
def test_duplicate_client_id_does_not_bump_again(user: User) -> None:
    first = record_completion(user=user, difficulties=["novice"], client_id="same")
    second = record_completion(user=user, difficulties=["expert"], client_id="same")
    assert first.row.score == TEN
    assert second.row.score == TEN
    assert second.points == TEN
    assert LearnerScore.objects.get(user=user).completions == [
        {"client_id": "same", "points": 10.0}
    ]


@pytest.mark.django_db
def test_new_row_decays_from_yesterday(user: User) -> None:
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)
    LearnerScore.objects.create(
        user=user,
        date=yesterday,
        starting_score=ZERO,
        score=TWENTY,
    )
    completion = record_completion(user=user, difficulties=["novice"], client_id="c1")
    assert_decay_from_yesterday(completion, user, yesterday)


@pytest.mark.django_db
def test_new_row_floors_decay_at_zero(user: User) -> None:
    today = timezone.localdate()
    LearnerScore.objects.create(
        user=user,
        date=today - timedelta(days=3),
        starting_score=ZERO,
        score=TEN,
    )
    completion = record_completion(user=user, difficulties=["novice"], client_id="c1")
    assert completion.row.starting_score == ZERO
    assert completion.row.score == TEN
