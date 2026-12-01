#!/usr/bin/env python3
"""
Build data/hsk/cards.json from downloaded HSK raw level files.
Usage: uv run scripts/build_card_data.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from card_build.cards import LEVELS, build_cards  # noqa: E402
from card_build.cards import build_cards_from_entries as build_cards_from_entries  # noqa: E402
from card_build.meanings import choose_english_basic as choose_english_basic  # noqa: E402
from card_build.meanings import useful_meanings as useful_meanings  # noqa: E402

ROOT = SCRIPTS_DIR.parent
DEFAULT_RAW = ROOT / "data" / "hsk" / "raw"
DEFAULT_OUT = ROOT / "data" / "hsk" / "cards.json"


def _level_parts(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def _parse_levels(raw: str) -> tuple[int, ...]:
    try:
        levels = tuple(int(part) for part in _level_parts(raw))
    except ValueError:
        sys.exit("--levels must be comma-separated integers")
    if not levels:
        sys.exit("--levels must include at least one level")
    return levels


def _write_cards(out_path: Path, cards: list[dict]) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(cards, ensure_ascii=False, indent=2)
    out_path.write_text(f"{text}\n", encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW,
        help=f"Directory with {{1-7}}.json (default: {DEFAULT_RAW})",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"Output cards.json path (default: {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--levels",
        default=",".join(str(level) for level in LEVELS),
        help="Comma-separated levels to include (default: 1-7)",
    )
    return parser


def _resolved_paths(args: argparse.Namespace) -> tuple[Path, Path, tuple[int, ...]]:
    levels = _parse_levels(args.levels)
    raw_dir = args.raw_dir.expanduser().resolve()
    out_path = args.out.expanduser().resolve()
    return raw_dir, out_path, levels


def _run(raw_dir: Path, out_path: Path, levels: tuple[int, ...]) -> int:
    try:
        cards, dropped = build_cards(raw_dir, levels)
    except FileNotFoundError as exc:
        sys.exit(str(exc))

    _write_cards(out_path, cards)
    print(  # noqa: WPS421
        f"wrote {len(cards)} cards to {out_path} (dropped {dropped} junk forms)",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    return _run(*_resolved_paths(args))


if __name__ == "__main__":
    sys.exit(main())
