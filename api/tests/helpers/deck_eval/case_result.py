from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CaseResult:
    selected: list[int]
    name: str
    belonging_score: float
    outsider_score: float
