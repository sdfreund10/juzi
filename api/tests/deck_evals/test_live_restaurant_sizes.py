from __future__ import annotations

import pytest

from api.tests.helpers.deck_eval.live_cases import (
    assert_size_forty,
    assert_size_sixty,
    assert_size_twenty,
)
from api.tests.helpers.deck_eval.reporter import live
from api.tests.helpers.deck_eval.scoring import cards
from api.tests.helpers.deck_eval.vocab import FOOD, POOR, RESTAURANT


@live
@pytest.mark.deck_eval
def test_twenty_card_request_fills_from_thirty_and_drops_unrelated() -> None:
    "Base case - 20 cards requested, 20 good candidates"
    belonging = cards(FOOD[:20])
    outsiders = cards(POOR[:10])
    assert_size_twenty(RESTAURANT, belonging, outsiders)


@live
@pytest.mark.deck_eval
def test_forty_card_request_stays_under_size_and_skips_unrelated() -> None:
    "Ask for more cards than there are belonging candidates"
    belonging = cards(FOOD[:20])
    outsiders = cards(POOR[:10])
    assert_size_forty(RESTAURANT, belonging, outsiders)


@live
@pytest.mark.deck_eval
def test_sixty_card_request_drops_most_poor_matches() -> None:
    belonging = cards(FOOD[:30])
    outsiders = cards(POOR[:50])
    assert_size_sixty(RESTAURANT, belonging, outsiders)
