from __future__ import annotations

import pytest

from api.models import Word
from api.services.deck.pick import DeckUnavailable
from api.tests.helpers.deck_eval.runner import run_case
from api.tests.helpers.deck_eval.scenario import board
from api.tests.helpers.deck_eval.scoring import cards
from api.tests.helpers.deck_eval.vocab import FOOD, POOR, RESTAURANT


def _raise_unavailable(
    _prompt: str,
    _size: int,
    _words: list[Word],
) -> tuple[list[int], str, float, float | None]:
    raise DeckUnavailable


def test_a_failed_pick_is_only_the_error(monkeypatch) -> None:
    monkeypatch.setattr(
        "api.tests.helpers.deck_eval.runner.select_ids",
        _raise_unavailable,
    )
    board.clear()
    _assert_unavailable_row()
    board.clear()


def _assert_unavailable_row() -> None:
    belonging = cards(FOOD[:1])
    outsiders = cards(POOR[:1])
    with pytest.raises(AssertionError, match="size-20"):
        run_case("size-20", RESTAURANT, 20, belonging, outsiders)
    row = board.rows[-1]
    assert row.latency_s is None
    assert row.cost is None
    assert row.failure == "deck unavailable"
