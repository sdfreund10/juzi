from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Scenario:
    label: str
    belonging: float
    outsiders: float
    belonging_kept: int
    belonging_total: int
    outsiders_left_out: int
    outsiders_total: int
    selected: int
    latency_s: float | None
    name: str
    cost: float | None = None
    passed: bool | None = None
    failure: str = ""


@dataclass
class ResultsBoard:
    rows: list[Scenario] = field(default_factory=list)

    def append(self, row: Scenario) -> None:
        self.rows.append(row)

    def clear(self) -> None:
        self.rows.clear()

    def pending(self) -> Scenario | None:
        for row in reversed(self.rows):
            if row.passed is None:
                return row
        return None


board = ResultsBoard()
