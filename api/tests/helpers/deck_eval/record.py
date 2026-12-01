from __future__ import annotations

from api.tests.helpers.deck_eval.case_deck import CaseDeck
from api.tests.helpers.deck_eval.pick_outcome import PickOutcome
from api.tests.helpers.deck_eval.scenario import Scenario, board
from api.tests.helpers.deck_eval.scoring import score_pick
from api.tests.helpers.deck_eval.vocab import Card


def record_pick(case: CaseDeck, outcome: PickOutcome) -> tuple[float, float]:
    scores = _scores_for(case.belonging, case.outsiders, outcome)
    board.append(
        Scenario(
            label=case.label,
            belonging=scores.belonging,
            outsiders=scores.outsiders,
            belonging_kept=scores.kept,
            belonging_total=len(case.belonging),
            outsiders_left_out=scores.left_out,
            outsiders_total=len(case.outsiders),
            selected=len(outcome.selected),
            latency_s=outcome.seconds,
            name=outcome.name,
            cost=outcome.cost,
            passed=False if outcome.failure else None,
            failure=outcome.failure,
        )
    )
    return scores.belonging, scores.outsiders


class _Scores:
    def __init__(self, belonging: float, outsiders: float, kept: int, left_out: int) -> None:
        self.belonging = belonging
        self.outsiders = outsiders
        self.kept = kept
        self.left_out = left_out


def _scores_for(
    belonging: list[Card],
    outsiders: list[Card],
    outcome: PickOutcome,
) -> _Scores:
    if outcome.failure:
        return _Scores(0.0, 0.0, 0, 0)
    belonging_ids = {card.id for card in belonging}
    outsider_ids = {card.id for card in outsiders}
    chosen = set(outcome.selected)
    belonging_score, outsider_score = score_pick(
        belonging_ids,
        outsider_ids,
        outcome.selected,
    )
    return _Scores(
        belonging_score,
        outsider_score,
        len(chosen & belonging_ids),
        len(outsider_ids - chosen),
    )


def record_unavailable(case: CaseDeck, *, name: str = "") -> None:
    record_pick(
        case,
        PickOutcome(selected=[], name=name, seconds=None, cost=None, failure="deck unavailable"),
    )
