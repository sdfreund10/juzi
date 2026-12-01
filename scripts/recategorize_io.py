"""Filesystem helpers for the temp recategorize script."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path


def maybe_backup(in_path: Path, out_path: Path) -> None:
    if out_path != in_path:
        return
    backup = in_path.with_suffix(f"{in_path.suffix}.bak")
    if not backup.exists():
        shutil.copy2(in_path, backup)
        print(f"Created backup: {backup}")  # noqa: WPS421


def load_rows(in_path: Path, out_path: Path) -> list[dict]:
    if not in_path.is_file():
        sys.exit(f"Input not found: {in_path}")
    all_rows = json.loads(in_path.read_text(encoding="utf-8"))
    if not isinstance(all_rows, list):
        sys.exit(f"Input file must be a JSON array: {in_path}")
    maybe_backup(in_path, out_path)
    return all_rows
