from __future__ import annotations

import random

from api.models import Word
from api.services.deck.pick import DeckUnavailable, saved_ids, select_ids
from api.tests.helpers.deck_eval.case_deck import CaseDeck
from api.tests.helpers.deck_eval.case_result import CaseResult
from api.tests.helpers.deck_eval.pick_outcome import PickOutcome
from api.tests.helpers.deck_eval.record import record_pick, record_unavailable
from api.tests.helpers.deck_eval.vocab import Card


def candidate(card: Card) -> Word:
    return Word(
        id=card.id,
        chinese=card.chinese,
        pinyin=card.pinyin,
        english_basic=card.english,
        hsk_level=card.hsk_level,
    )


def run_case(
    label: str,
    prompt: str,
    size: int,
    belonging: list[Card],
    outsiders: list[Card],
) -> CaseResult:
    case = CaseDeck(label=label, belonging=belonging, outsiders=outsiders)
    return _run_case(case, prompt, size)


def _run_case(case: CaseDeck, prompt: str, size: int) -> CaseResult:
    deck = _shuffled_deck(case.belonging, case.outsiders)
    words = [candidate(member) for member in deck]
    outcome = _pick_outcome(case, prompt, size, words, deck)
    belonging_score, outsider_score = record_pick(case, outcome)
    return CaseResult(
        selected=outcome.selected,
        name=outcome.name,
        belonging_score=belonging_score,
        outsider_score=outsider_score,
    )


def _shuffled_deck(belonging: list[Card], outsiders: list[Card]) -> list[Card]:
    deck = [*belonging, *outsiders]
    random.shuffle(deck)
    for card_id, entry in enumerate(deck, start=1):
        entry.id = card_id
    return deck


def _pick_outcome(case, prompt, size, words, deck) -> PickOutcome:
    returned, name, seconds, cost = _select_ids(case, prompt, size, words)
    selected = _saved_ids(case, returned, deck, size, name)
    return PickOutcome(selected=selected, name=name, seconds=seconds, cost=cost)


def _select_ids(case, prompt, size, words):
    try:
        return select_ids(prompt, size, words)
    except DeckUnavailable as exc:
        record_unavailable(case)
        raise AssertionError(
            f"deck eval case={case.label} failed: deck unavailable",
        ) from exc


def _saved_ids(case, returned, deck, size, name):
    deck_ids = {member.id for member in deck}
    try:
        return saved_ids(returned, deck_ids, size)
    except DeckUnavailable as exc:
        record_unavailable(case, name=name)
        raise AssertionError(
            f"deck eval case={case.label} failed: deck unavailable",
        ) from exc
