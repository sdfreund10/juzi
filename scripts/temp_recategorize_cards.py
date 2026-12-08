"""Reclassify prepped cards to the shared study-category allowlist.

Usage:
  uv run scripts/temp_recategorize_cards.py --limit 20
  uv run scripts/temp_recategorize_cards.py --workers 12
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from card_files import write_rows  # noqa: E402
from card_recategorize.analyze import OPENROUTER_API_KEY  # noqa: E402
from card_recategorize.normalize import (  # noqa: E402
    apply_limit,
    load_rows,
    normalize_or_queue,
)
from card_recategorize.process import DEFAULT_WORKERS, process_cards  # noqa: E402

DEFAULT_IN = ROOT / "data" / "hsk" / "prepped_cards.json"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="in_path", type=Path, default=DEFAULT_IN)
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Defaults to updating the input file",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only recategorize the first N cards",
    )
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    return parser


def _validate_args(args: argparse.Namespace) -> None:
    if args.workers < 1:
        sys.exit("--workers must be at least 1")
    if args.limit is not None and args.limit < 1:
        sys.exit("--limit must be at least 1")
    if not OPENROUTER_API_KEY:
        sys.exit("OPENROUTER_API_KEY is not set")


def _recategorize(
    all_rows: list[dict],
    pending: list[dict],
    out_path: Path,
    workers: int,
) -> None:
    print(  # noqa: WPS421
        f"Recategorizing {len(pending)} cards with {workers} workers.",
    )
    totals = process_cards(pending, all_rows, out_path, workers)
    avg = totals[1] / len(pending)
    print(  # noqa: WPS421
        f"Recategorized {len(pending)} cards; spend=${totals[0]:.6f}; "
        f"avg_latency={avg:.1f}ms; output={out_path}"
    )


def _finish(
    all_rows: list[dict],
    pending: list[dict],
    normalized: int,
    out_path: Path,
    workers: int,
) -> int:
    if normalized:
        write_rows(out_path, all_rows)
    if not pending:
        print(  # noqa: WPS421
            f"No cards need recategorization; normalized {normalized} category values.",
        )
        return 0
    _recategorize(all_rows, pending, out_path, workers)
    return 0


def _paths(args: argparse.Namespace) -> tuple[Path, Path]:
    in_path = args.in_path.expanduser().resolve()
    out_path = (args.out or in_path).expanduser().resolve()
    return in_path, out_path


def _run(args: argparse.Namespace) -> int:
    _validate_args(args)
    paths = _paths(args)
    all_rows = load_rows(paths[0], paths[1])
    queued = normalize_or_queue(all_rows)
    pending = apply_limit(queued[0], args.limit)
    return _finish(all_rows, pending, queued[1], paths[1], args.workers)


def main(argv: list[str] | None = None) -> int:
    return _run(_build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
