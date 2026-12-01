"""Learner score value types."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from api.models import LearnerScore


@dataclass(frozen=True)
class LearnerScorePoint:
    date: date
    score: Decimal


@dataclass(frozen=True)
class LearnerScoreSnapshot:
    score: Decimal
    days: list[LearnerScorePoint]


@dataclass(frozen=True)
class CompletionResult:
    row: LearnerScore
    points: Decimal
    client_id: str
