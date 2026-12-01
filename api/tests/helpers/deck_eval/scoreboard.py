from __future__ import annotations

from api.services.deck.pick import deck_chat_model
from api.tests.helpers.deck_eval.scenario import Scenario, board
from api.tests.helpers.deck_eval.scoreboard_format import (
    belonging_fragment,
    cost_summary,
    outsiders_fragment,
    timing_text,
)


def write_scoreboard(reporter) -> None:
    failed = sum(row.passed is not True for row in board.rows)
    passed = sum(row.passed is True for row in board.rows)
    reporter.write_sep("=", "deck eval results", bold=True)
    reporter.write_line(deck_chat_model())
    summary = f"{failed} failed, {passed} passed"
    reporter.write_line(summary, red=failed > 0, green=failed == 0)
    for row in board.rows:
        write_row(reporter, row)
    total = total_line(board.rows)
    if total:
        reporter.write_line(total)


def write_row(reporter, row: Scenario) -> None:
    mark = "PASS" if row.passed else "FAIL"
    reporter.write_line(
        row_line(mark, row),
        green=row.passed is True,
        red=row.passed is not True,
    )
    if row.failure:
        reporter.write_line(f"      {row.failure}", red=True)


def row_line(mark: str, row: Scenario) -> str:
    kept = f"{row.belonging_kept}/{row.belonging_total}"
    left = f"{row.outsiders_left_out}/{row.outsiders_total}"
    return _join_row(mark, row, kept, left)


def _join_row(mark: str, row: Scenario, kept: str, left: str) -> str:
    head = f"{mark}  {row.label:<16}"
    body = _row_body(row, kept, left)
    return f"{head} {body}"


def _row_body(row: Scenario, kept: str, left: str) -> str:
    timing = timing_text(row.latency_s)
    mid = belonging_fragment(row.belonging, kept)
    tail = outsiders_fragment(row.outsiders, left)
    end = f"selected {row.selected:>2}  {timing}  {row.name}"
    return f"{mid}  {tail}  {end}"


def total_line(rows: list[Scenario]) -> str | None:
    """Sum the latency and cost a finished pick returned."""
    measured = [row for row in rows if row.latency_s is not None]
    if not measured:
        return None
    latency = sum(row.latency_s for row in measured if row.latency_s is not None)
    latency_text = format(latency, ".3f")
    return f"total  {latency_text}s  cost {cost_summary(measured)}"
