from __future__ import annotations

from decimal import Decimal

import pytest

from api.services.learner_score import points_for_difficulties


@pytest.mark.parametrize(
    ("difficulties", "expected"),
    [
        (["novice"], Decimal("10")),
        (["intermediate"], Decimal("12.5")),
        (["advanced"], Decimal("15")),
        (["expert"], Decimal("20")),
        (["novice", "intermediate"], Decimal("15")),
        (["expert", "novice"], Decimal("22.5")),
    ],
)
def test_points_for_difficulties(difficulties: list[str], expected: Decimal) -> None:
    assert points_for_difficulties(difficulties) == expected
