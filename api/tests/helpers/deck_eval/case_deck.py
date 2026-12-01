from __future__ import annotations

from dataclasses import dataclass

from api.tests.helpers.deck_eval.vocab import Card


@dataclass(frozen=True)
class CaseDeck:
    label: str
    belonging: list[Card]
    outsiders: list[Card]
