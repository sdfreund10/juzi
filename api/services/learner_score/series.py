"""Calendar series reads for learner scores."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import AbstractBaseUser
from django.utils import timezone

from api.models import LearnerScore
from api.services.learner_score.points import ZERO_SCORE, decayed_score
from api.services.learner_score.types import LearnerScorePoint, LearnerScoreSnapshot

DEFAULT_SERIES_DAYS = 14
MAX_SERIES_DAYS = 90


def latest_score_before(user: AbstractBaseUser, before: date) -> LearnerScore | None:
    prior = LearnerScore.objects.filter(user=user, date__lt=before)
    return prior.order_by("-date").first()


def _rows_in_window(
    user: AbstractBaseUser,
    *,
    start: date,
    today: date,
) -> dict[date, LearnerScore]:
    rows = LearnerScore.objects.filter(user=user, date__gte=start, date__lte=today)
    return {row.date: row for row in rows}


def _score_on_day(
    day: date,
    *,
    by_date: dict[date, LearnerScore],
    anchor: LearnerScore | None,
) -> tuple[Decimal, LearnerScore | None]:
    try:
        row = by_date[day]
    except KeyError:
        if anchor is None:
            return ZERO_SCORE, None
        return decayed_score(anchor.score, from_date=anchor.date, to_date=day), anchor
    return row.score, row


def _series_for_window(
    *,
    user: AbstractBaseUser,
    start: date,
    today: date,
) -> list[LearnerScorePoint]:
    by_date = _rows_in_window(user, start=start, today=today)
    # Quiet days at the start of the window still decay from the latest earlier row.
    anchor = latest_score_before(user, start)

    series: list[LearnerScorePoint] = []
    day = start
    while day <= today:
        score, anchor = _score_on_day(day, by_date=by_date, anchor=anchor)
        series.append(LearnerScorePoint(date=day, score=score))
        day += timedelta(days=1)
    return series


def get_learner_score(
    *,
    user: AbstractBaseUser,
    days: int = DEFAULT_SERIES_DAYS,
) -> LearnerScoreSnapshot:
    """Return today's score and a calendar series without writing rows."""
    today = timezone.localdate()
    window = max(1, min(days, MAX_SERIES_DAYS))
    start = today - timedelta(days=window - 1)
    series = _series_for_window(user=user, start=start, today=today)
    current = series[-1].score if series else ZERO_SCORE
    return LearnerScoreSnapshot(score=current, days=series)
