from __future__ import annotations

import pytest

from api.tests.helpers.deck_eval.live_cases import assert_named_pick
from api.tests.helpers.deck_eval.reporter import live
from api.tests.helpers.deck_eval.scoring import cards
from api.tests.helpers.deck_eval.vocab import (
    FOOD,
    POOR,
    RESTAURANT,
    WEDDING,
    WEDDING_PROMPT,
)


@live
@pytest.mark.deck_eval
@pytest.mark.parametrize(
    ("label", "prompt", "hints", "belonging", "outsiders"),
    [
        pytest.param(
            "name-wedding",
            WEDDING_PROMPT,
            ("parent", "wedding", "family", "spring", "taipei"),
            cards(WEDDING),
            cards(POOR[:2]),
            id="name-wedding",
        ),
        pytest.param(
            "name-restaurant",
            RESTAURANT,
            ("food", "restaurant", "dining", "meal", "order"),
            cards(FOOD[:6]),
            cards(POOR[:2]),
            id="name-restaurant",
        ),
    ],
)
def test_the_deck_name_condenses_the_prompt(label, prompt, hints, belonging, outsiders) -> None:
    assert_named_pick(label, prompt, hints, belonging, outsiders)
