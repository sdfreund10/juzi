"""Concurrent card recategorization with checkpointing."""

from __future__ import annotations

import sys
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from card_files import write_rows

from card_recategorize.analyze import categorize_card

DEFAULT_WORKERS = 12
KEY_FAILURE = "failure"
KEY_FAILED_CARD = "failed_card"
DictAny = dict[str, Any]


@dataclass
class RecatRun:
    all_rows: list[DictAny]
    out_path: Path
    futures: dict[Future, DictAny]
    state: DictAny


def _apply_category(
    card: DictAny,
    category: str,
    metrics: DictAny,
    run: RecatRun,
) -> tuple[float, float]:
    card["categories"] = category
    write_rows(run.out_path, run.all_rows)
    cost = metrics.get("cost")
    added_cost = float(cost) if isinstance(cost, (int, float)) else 0
    return added_cost, float(metrics["latency_ms"])


def _on_success(
    card: DictAny,
    category: str,
    metrics: DictAny,
    run: RecatRun,
) -> None:
    added = _apply_category(card, category, metrics, run)
    run.state["total_cost"] += added[0]
    run.state["total_latency_ms"] += added[1]
    run.state["completed"] += 1
    cost = metrics.get("cost")
    print(  # noqa: WPS421
        f"[{run.state['completed']}/{run.state['pending_count']}] "
        f"{card['simplified']} ({card['pinyin']}) "
        f"{category} {metrics['latency_ms']}ms cost={cost}"
    )


def _handle_future(future: Future, card: DictAny, run: RecatRun) -> None:
    if future.cancelled():
        return
    try:
        category, metrics = future.result()
    except Exception as exc:
        if run.state[KEY_FAILURE] is None:
            run.state[KEY_FAILED_CARD] = card
            run.state[KEY_FAILURE] = exc
            for other in run.futures:
                if other is not future:
                    other.cancel()
        return
    _on_success(card, category, metrics, run)


def _exit_on_failure(state: DictAny) -> None:
    failure = state[KEY_FAILURE]
    failed_card = state[KEY_FAILED_CARD]
    if failure is None or failed_card is None:
        return
    sys.exit(
        f"Failed to categorize {failed_card.get('simplified')} "
        f"({failed_card.get('pinyin')}, HSK {failed_card.get('hsk_level')}): {failure}. "
        "Successful in-flight results were saved; rerun to retry unfinished cards."
    )


def process_cards(
    cards: list[DictAny],
    all_rows: list[DictAny],
    out_path: Path,
    workers: int,
) -> tuple[float, float]:
    """Reclassify cards concurrently; checkpoint each successful result."""
    state: DictAny = {
        "total_cost": 0,
        "total_latency_ms": 0,
        KEY_FAILED_CARD: None,
        KEY_FAILURE: None,
        "completed": 0,
        "pending_count": len(cards),
    }
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(categorize_card, card): card for card in cards}
        run = RecatRun(all_rows, out_path, futures, state)
        for future in as_completed(futures):
            _handle_future(future, futures[future], run)

    _exit_on_failure(state)
    return float(state["total_cost"]), float(state["total_latency_ms"])
