from __future__ import annotations

from api.tests.helpers.deck_eval.case_result import CaseResult
from api.tests.helpers.deck_eval.runner import run_case
from api.tests.helpers.deck_eval.scoring import name_fits
from api.tests.helpers.deck_eval.vocab import Card


def assert_size_twenty(prompt: str, belonging: list[Card], outsiders: list[Card]) -> None:
    pick = run_case("size-20", prompt, 20, belonging, outsiders)
    assert len(pick.selected) == 20
    _assert_perfect(pick)


def assert_size_forty(prompt: str, belonging: list[Card], outsiders: list[Card]) -> None:
    pick = run_case("size-40", prompt, 40, belonging, outsiders)
    assert pick.selected
    assert len(pick.selected) < 30
    _assert_perfect(pick)


def assert_size_sixty(prompt: str, belonging: list[Card], outsiders: list[Card]) -> None:
    pick = run_case("size-60", prompt, 60, belonging, outsiders)
    assert len(pick.selected) <= 60
    _assert_perfect(pick)


def _assert_perfect(pick: CaseResult) -> None:
    assert pick.belonging_score == 1.0, f"belonging {pick.belonging_score:.3f}"
    assert pick.outsider_score == 1.0, f"outsiders {pick.outsider_score:.3f}"


def assert_named_pick(
    label: str,
    prompt: str,
    hints: tuple[str, ...],
    belonging: list[Card],
    outsiders: list[Card],
) -> None:
    pick = run_case(label, prompt, 20, belonging, outsiders)
    assert name_fits(pick.name, prompt, hints), pick.name
    _assert_perfect(pick)
