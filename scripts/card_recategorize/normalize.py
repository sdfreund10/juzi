"""Load cards and normalize existing category values before LLM recategorization."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from hsk_categories import STUDY_CATEGORIES

KEY_CATEGORIES = "categories"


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


def as_single_category(current: object) -> str | None:
    if isinstance(current, str) and current in STUDY_CATEGORIES:
        return current
    if isinstance(current, list) and len(current) == 1:
        only = current[0]
        if only in STUDY_CATEGORIES:
            return only
    return None


def normalize_or_queue(all_rows: list[dict]) -> tuple[list[dict], int]:
    pending: list[dict] = []
    normalized = 0
    for row in all_rows:
        category = as_single_category(row.get(KEY_CATEGORIES))
        if category is None:
            pending.append(row)
            continue
        if row.get(KEY_CATEGORIES) != category:
            row[KEY_CATEGORIES] = category
            normalized += 1
    return pending, normalized


def apply_limit(pending: list[dict], limit: int | None) -> list[dict]:
    if limit is None:
        return pending
    return pending[:limit]
