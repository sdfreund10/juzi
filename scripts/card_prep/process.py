"""Concurrent card analysis with checkpointing for prep_cards."""

from __future__ import annotations

import json
import sys
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from card_files import UTF8, write_rows

from card_prep.analyze import analyze_card
from card_prep.model import Card, prep_row

DEFAULT_WORKERS = 12
KEY_FAILURE = "failure"
KEY_FAILED_CARD = "failed_card"
DictAny = dict[str, Any]


@dataclass
class PrepRun:
    rows: list[DictAny]
    out_path: Path
    log_path: Path
    futures: dict[Future, Card]
    state: DictAny


def append_log(path: Path, entry: DictAny) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding=UTF8) as log_file:
        log_file.write(f"{json.dumps(entry, ensure_ascii=False)}\n")


def _record_success(
    card: Card,
    analysis: DictAny,
    metrics: DictAny,
    run: PrepRun,
) -> tuple[float, float]:
    run.rows.append(prep_row(card, analysis))
    write_rows(run.out_path, run.rows)
    append_log(run.log_path, metrics)
    cost = metrics.get("cost")
    added_cost = float(cost) if isinstance(cost, (int, float)) else 0
    return added_cost, float(metrics["latency_ms"])


def _on_success(card: Card, analysis: DictAny, metrics: DictAny, run: PrepRun) -> None:
    added = _record_success(card, analysis, metrics, run)
    run.state["total_cost"] += added[0]
    run.state["total_latency_ms"] += added[1]
    run.state["completed"] += 1
    cost = metrics.get("cost")
    print(  # noqa: WPS421
        f"[{run.state['completed']}/{run.state['pending_count']}] "
        f"{card['simplified']} ({card['pinyin']}) "
        f"{metrics['latency_ms']}ms cost={cost}"
    )


def _handle_future(future: Future, card: Card, run: PrepRun) -> None:
    if future.cancelled():
        return
    try:
        analysis, metrics = future.result()
    except Exception as exc:
        if run.state[KEY_FAILURE] is None:
            run.state[KEY_FAILED_CARD] = card
            run.state[KEY_FAILURE] = exc
            for other in run.futures:
                if other is not future:
                    other.cancel()
        return
    _on_success(card, analysis, metrics, run)


def _exit_on_failure(state: DictAny) -> None:
    failure = state[KEY_FAILURE]
    failed_card = state[KEY_FAILED_CARD]
    if failure is None or failed_card is None:
        return
    sys.exit(
        f"Failed to analyze {failed_card['simplified']} ({failed_card['pinyin']}, "
        f"HSK {failed_card['hsk_level']}): {failure}. "
        "Successful in-flight cards were saved; rerun to retry unfinished cards."
    )


def process_pending_cards(
    pending: list[Card],
    rows: list[DictAny],
    out_path: Path,
    log_path: Path,
    workers: int,
) -> tuple[float, float]:
    """Analyze pending cards concurrently and checkpoint each successful result."""
    state: DictAny = {
        "total_cost": 0,
        "total_latency_ms": 0,
        KEY_FAILED_CARD: None,
        KEY_FAILURE: None,
        "completed": 0,
        "pending_count": len(pending),
    }
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(analyze_card, card): card for card in pending}
        run = PrepRun(rows, out_path, log_path, futures, state)
        for future in as_completed(futures):
            _handle_future(future, futures[future], run)

    _exit_on_failure(state)
    return float(state["total_cost"]), float(state["total_latency_ms"])
