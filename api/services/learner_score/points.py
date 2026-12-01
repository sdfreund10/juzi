"""Point weights and daily decay for learner scores."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import MappingProxyType

from api.models import Learner

DAILY_DECAY = Decimal("5")
BASE_POINTS = Decimal("10")
EXTRA_BAND_BONUS = Decimal("0.25")
ZERO_SCORE = Decimal("0")

BAND_WEIGHT = MappingProxyType(
    {
        Learner.ProficiencyLevel.NOVICE: Decimal("1"),
        Learner.ProficiencyLevel.INTERMEDIATE: Decimal("1.25"),
        Learner.ProficiencyLevel.ADVANCED: Decimal("1.5"),
        Learner.ProficiencyLevel.EXPERT: Decimal("2"),
    }
)


def points_for_difficulties(difficulties: list[str]) -> Decimal:
    """Points for one finished session from its difficulty bands."""
    weights = [BAND_WEIGHT[band] for band in difficulties]
    highest = max(weights)
    extras = len(weights) - 1
    return BASE_POINTS * (highest + EXTRA_BAND_BONUS * extras)


def decayed_score(score: Decimal, *, from_date: date, to_date: date) -> Decimal:
    """Apply flat daily decay from ``from_date`` to ``to_date``, floored at 0."""
    days_between = (to_date - from_date).days
    if days_between <= 0:
        return score
    return max(ZERO_SCORE, score - DAILY_DECAY * days_between)
