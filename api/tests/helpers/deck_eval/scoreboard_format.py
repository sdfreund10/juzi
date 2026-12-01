from __future__ import annotations

from api.tests.helpers.deck_eval.scenario import Scenario


def belonging_fragment(score: float, kept: str) -> str:
    score_text = format(score, ".3f")
    return f"belonging {score_text} kept {kept:>5}"


def outsiders_fragment(score: float, left: str) -> str:
    score_text = format(score, ".3f")
    return f"outsiders {score_text} left out {left:>5}"


def timing_text(latency_s: float | None) -> str:
    if latency_s is None:
        return "      "
    seconds = format(latency_s, "5.3f")
    return f"{seconds}s"


def cost_summary(measured: list[Scenario]) -> str:
    known = [row.cost for row in measured if row.cost is not None]
    absent = sum(row.cost is None for row in measured)
    if not known:
        return "absent"
    total_text = format(sum(known), ".6f")
    if absent:
        return f"${total_text} ({absent} absent)"
    return f"${total_text}"
