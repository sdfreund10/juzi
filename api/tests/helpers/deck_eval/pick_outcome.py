from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PickOutcome:
    selected: list[int]
    name: str
    seconds: float | None
    cost: float | None
    failure: str = ""
