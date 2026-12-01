from __future__ import annotations

from api.tests.helpers.deck_eval.scoring import cards, name_fits, score_pick
from api.tests.helpers.deck_eval.vocab import FOOD, POOR, RESTAURANT


def test_case_sizes_match_the_requests() -> None:
    belonging = cards(FOOD[:20])
    outsiders = cards(POOR[:10])
    assert len(belonging) + len(outsiders) == 30
    assert len(belonging) == 20
    belonging = cards(FOOD[:30])
    outsiders = cards(POOR[:50])
    assert len(belonging) + len(outsiders) == 80
    assert len(outsiders) > 40


def test_score_rewards_kept_belonging_cards_and_skipped_outsiders() -> None:
    belonging = {1, 2, 3, 4}
    outsiders = {5, 6}
    belonging_score, outsider_score = score_pick(belonging, outsiders, [1, 5])
    assert belonging_score == 0.25
    assert outsider_score == 0.5
    belonging_score, outsider_score = score_pick({1, 2}, {3}, [])
    assert belonging_score == 0.0
    assert outsider_score == 1.0


def test_name_check_accepts_a_short_hint_and_rejects_the_prompt() -> None:
    prompt = RESTAURANT
    assert name_fits("Restaurant food", prompt, ("food", "restaurant"))
    assert not name_fits(prompt, prompt, ("food", "restaurant"))
    assert not name_fits("Airport words", prompt, ("food", "restaurant"))
