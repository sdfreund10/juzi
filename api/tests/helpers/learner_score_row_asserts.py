from __future__ import annotations

from decimal import Decimal

from django.utils import timezone

from api.models import LearnerScore
from api.tests.helpers.learner_score_decimals import TEN, TWENTY, ZERO


def assert_first_novice_scores(completion) -> None:
    assert completion.row.date == timezone.localdate()
    assert completion.row.starting_score == ZERO
    assert completion.row.score == TEN
    assert completion.points == TEN


def assert_first_novice_side_effects(completion, user) -> None:
    assert completion.row.completions == [{"client_id": "c1", "points": 10.0}]
    assert LearnerScore.objects.filter(user=user).count() == 1


def assert_same_day_bump(completion, user) -> None:
    assert LearnerScore.objects.filter(user=user).count() == 1
    assert completion.row.starting_score == ZERO
    assert completion.row.score == TWENTY
    assert completion.points == TEN


def assert_decay_from_yesterday(completion, user, yesterday) -> None:
    assert completion.row.starting_score == Decimal("15")
    assert completion.row.score == Decimal("25")
    assert LearnerScore.objects.filter(user=user).count() == 2
    earlier = LearnerScore.objects.get(user=user, date=yesterday)
    assert earlier.score == TWENTY
