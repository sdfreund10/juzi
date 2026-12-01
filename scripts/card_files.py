"""Atomic JSON array read/write for HSK card pipelines."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

UTF8 = "utf-8"


def load_rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    payload = json.loads(path.read_text(encoding=UTF8))
    if not isinstance(payload, list):
        sys.exit(f"Output file must be a JSON array: {path}")
    return payload


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    """Atomically write the current card data."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(f"{path.suffix}.tmp")
    text = json.dumps(rows, ensure_ascii=False, indent=2)
    temp_path.write_text(f"{text}\n", encoding=UTF8)
    temp_path.replace(path)
