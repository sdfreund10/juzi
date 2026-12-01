"""Build cards.json rows from downloaded HSK raw level files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

from card_build.meanings import choose_english_basic, useful_meanings

LEVELS = (1, 2, 3, 4, 5, 6, 7)
Levels = tuple[int, ...]
CardRow = dict
CardsResult = tuple[list[CardRow], int]


class Form(TypedDict):
    traditional: str
    transcriptions: dict[str, str]
    meanings: list[str]
    classifiers: list[str]


class Entry(TypedDict):
    simplified: str
    radical: str
    frequency: int
    pos: list[str]
    forms: list[Form]


def card_from_form(
    entry: Entry,
    form: Form,
    level: int,
    meanings: list[str],
) -> CardRow:
    return {
        "hsk_level": level,
        "simplified": entry["simplified"].strip(),
        "chinese": form["traditional"].strip(),
        "pinyin": form["transcriptions"]["pinyin"].strip(),
        "english_basic": choose_english_basic(meanings),
    }


def _cards_for_entry(entry: Entry, level: int) -> CardsResult:
    cards: list[CardRow] = []
    dropped = 0
    for form in entry["forms"]:
        pinyin = form["transcriptions"]["pinyin"]
        meanings = useful_meanings(form["meanings"], pinyin)
        if not meanings:
            dropped += 1
            continue
        cards.append(card_from_form(entry, form, level, meanings))
    return cards, dropped


def build_cards_from_entries(entries: list[Entry], level: int) -> CardsResult:
    all_cards: list[CardRow] = []
    dropped = 0
    for entry in entries:
        cards, entry_dropped = _cards_for_entry(entry, level)
        all_cards.extend(cards)
        dropped += entry_dropped
    return all_cards, dropped


def _load_level_cards(raw_dir: Path, level: int) -> CardsResult:
    path = raw_dir / f"{level}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Missing raw level file: {path}")
    entries = json.loads(path.read_text(encoding="utf-8"))
    return build_cards_from_entries(entries, level)


def build_cards(raw_dir: Path, levels: Levels) -> CardsResult:
    all_cards: list[CardRow] = []
    dropped_total = 0
    for level in levels:
        cards, dropped = _load_level_cards(raw_dir, level)
        all_cards.extend(cards)
        dropped_total += dropped
    return all_cards, dropped_total
