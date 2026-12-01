from __future__ import annotations

from api.tests.helpers.deck_eval.scenario import Scenario
from api.tests.helpers.deck_eval.scoreboard import total_line


def _row(latency_s: float | None, cost: float | None = None) -> Scenario:
    return Scenario(
        label="size-20",
        belonging=1.0,
        outsiders=1.0,
        belonging_kept=20,
        belonging_total=20,
        outsiders_left_out=10,
        outsiders_total=10,
        selected=20,
        latency_s=latency_s,
        name="Food",
        cost=cost,
    )


def test_scoreboard_total_skips_a_parse_or_validation_failure() -> None:
    rows = [_row(1.25, 0.0001), _row(None)]
    assert total_line(rows) == "total  1.250s  cost $0.000100"
    assert total_line([_row(None)]) is None


def test_scoreboard_totals_returned_latency_and_cost() -> None:
    rows = [_row(1.25, 0.0001), _row(0.5, 0.0002)]
    assert total_line(rows) == "total  1.750s  cost $0.000300"


def test_scoreboard_total_marks_a_missing_cost() -> None:
    mixed = [_row(1.0, 0.0001), _row(0.25, None)]
    assert total_line(mixed) == "total  1.250s  cost $0.000100 (1 absent)"
    missing = [_row(1.2, None), _row(0.3, None)]
    assert total_line(missing) == "total  1.500s  cost absent"
