"""
Take data from data/hsk/cards.json and prep it for use in the app.
Filter out less useful cards, recategorize some cards, and add supporting data.

Usage:
  uv run scripts/prep_cards.py --limit 100
  uv run scripts/prep_cards.py --workers 12
  uv run scripts/prep_cards.py --force
  uv run scripts/prep_cards.py
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from card_prep.analyze import OPENROUTER_API_KEY  # noqa: E402
from card_prep.pending import load_pending_for_args  # noqa: E402
from card_prep.process import DEFAULT_WORKERS, process_pending_cards  # noqa: E402

DEFAULT_IN = ROOT / "data" / "hsk" / "cards.json"
DEFAULT_OUT = ROOT / "data" / "hsk" / "prepped_cards.json"
DEFAULT_LOG_DIR = ROOT / "data" / "hsk" / "logs"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--in",
        dest="in_path",
        type=Path,
        default=DEFAULT_IN,
        help=f"Input cards.json (default: {DEFAULT_IN})",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"Output prepped JSON (default: {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only process the first N unprocessed cards (useful for smoke tests)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Number of cards to analyze concurrently (default: {DEFAULT_WORKERS})",
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIR,
        help=f"Directory for per-run JSONL logs (default: {DEFAULT_LOG_DIR})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-analyze cards even if already in the output file (replaces matching rows)",
    )
    return parser


def _validate_args(args: argparse.Namespace) -> None:
    if args.limit is not None and args.limit < 1:
        sys.exit("--limit must be at least 1")
    if args.workers < 1:
        sys.exit("--workers must be at least 1")
    if not OPENROUTER_API_KEY:
        sys.exit("OPENROUTER_API_KEY is not set")


def _resolved_io(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    in_path = args.in_path.expanduser().resolve()
    out_path = args.out.expanduser().resolve()
    log_dir = args.log_dir.expanduser().resolve()
    if not in_path.is_file():
        sys.exit(f"Input not found: {in_path}")
    return in_path, out_path, log_dir


def _print_summary(
    rows: list[dict],
    pending: list,
    out_path: Path,
    log_path: Path,
    totals: tuple[float, float],
) -> None:
    total_cost, total_latency_ms = totals
    avg = total_latency_ms / max(len(pending), 1)
    print(  # noqa: WPS421
        f"wrote {len(rows)} cards to {out_path} ({len(pending)} newly analyzed); "
        f"run spend=${total_cost:.6f} avg_latency={avg:.1f}ms; "
        f"log={log_path}"
    )


def _analyze(
    rows: list[dict],
    pending: list,
    out_path: Path,
    log_dir: Path,
    workers: int,
) -> None:
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    log_path = log_dir / f"prep_cards_{run_id}.jsonl"
    totals = process_pending_cards(pending, rows, out_path, log_path, workers)
    _print_summary(rows, pending, out_path, log_path, totals)


def _run(args: argparse.Namespace) -> int:
    _validate_args(args)
    paths = _resolved_io(args)
    rows, pending = load_pending_for_args(
        (paths[0], paths[1]),
        force=args.force,
        limit=args.limit,
    )
    _analyze(rows, pending, paths[1], paths[2], args.workers)
    return 0


def main(argv: list[str] | None = None) -> int:
    return _run(_build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
