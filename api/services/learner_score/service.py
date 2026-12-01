"""Record deck completions onto the learner score."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from api.models import LearnerScore
from api.services.learner_score.points import ZERO_SCORE, decayed_score, points_for_difficulties
from api.services.learner_score.series import latest_score_before
from api.services.learner_score.types import CompletionResult


def _starting_score_for(user: AbstractBaseUser, on_date: date) -> Decimal:
    previous = latest_score_before(user, on_date)
    if previous is None:
        return ZERO_SCORE
    return decayed_score(previous.score, from_date=previous.date, to_date=on_date)


def _points_for_client_id(completions: list, client_id: str) -> Decimal | None:
    for entry in completions:
        if entry["client_id"] == client_id:
            return Decimal(str(entry["points"]))
    return None


@transaction.atomic
def record_completion(
    *,
    user: AbstractBaseUser,
    difficulties: list[str],
    client_id: str,
) -> CompletionResult:
    """Create or bump today's LearnerScore for a finished deck.

    ``client_id`` makes the write idempotent: a repeated id does not add points again.
    """
    today = timezone.localdate()
    points = points_for_difficulties(difficulties)

    row = LearnerScore.objects.select_for_update().filter(user=user, date=today).first()
    if row is None:
        starting = _starting_score_for(user, today)
        row = LearnerScore.objects.create(
            user=user,
            date=today,
            starting_score=starting,
            score=starting + points,
            completions=[{"client_id": client_id, "points": float(points)}],
        )
        return CompletionResult(row=row, points=points, client_id=client_id)

    existing_points = _points_for_client_id(row.completions, client_id)
    if existing_points is not None:
        return CompletionResult(row=row, points=existing_points, client_id=client_id)

    row.score += points
    row.completions = [
        *row.completions,
        {"client_id": client_id, "points": float(points)},
    ]
    row.save(update_fields=["score", "completions"])
    return CompletionResult(row=row, points=points, client_id=client_id)
