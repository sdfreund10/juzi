"""Select and resume pending cards for prep_cards."""

from __future__ import annotations

import json
from pathlib import Path

from card_files import load_rows, write_rows

from card_prep.model import Card, card_key


def select_pending(cards: list[Card], done: set, limit: int | None) -> list[Card]:
    if limit is None:
        return [card for card in cards if card_key(card) not in done]
    limited: list[Card] = []
    for card in cards:
        if card_key(card) not in done:
            limited.append(card)
            if len(limited) >= limit:
                break
    return limited


def drop_force_matches(rows: list[dict], pending: list[Card]) -> list[dict]:
    pending_keys = {card_key(card) for card in pending}
    before = len(rows)
    kept = [row for row in rows if card_key(row) not in pending_keys]
    removed = before - len(kept)
    if removed:
        print(  # noqa: WPS421
            f"force: removed {removed} existing row(s) for {len(pending_keys)} card(s)",
        )
    return kept


def load_pending(
    in_path: Path,
    out_path: Path,
    *,
    force: bool,
    limit: int | None,
) -> tuple[list[dict], list[Card]]:
    rows = load_rows(out_path)
    done = set() if force else {card_key(row) for row in rows}
    if done:
        print(f"resuming with {len(done)} cards already in {out_path}")  # noqa: WPS421
    cards: list[Card] = json.loads(in_path.read_text(encoding="utf-8"))
    pending = select_pending(cards, done, limit)
    if force and pending:
        rows = drop_force_matches(rows, pending)
        write_rows(out_path, rows)
    return rows, pending


def load_pending_for_args(
    paths: tuple[Path, Path],
    *,
    force: bool,
    limit: int | None,
) -> tuple[list[dict], list[Card]]:
    return load_pending(paths[0], paths[1], force=force, limit=limit)
