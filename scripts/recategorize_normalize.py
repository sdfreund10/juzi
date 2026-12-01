"""Normalize existing category values before LLM recategorization."""

from __future__ import annotations

from hsk_categories import STUDY_CATEGORIES

KEY_CATEGORIES = "categories"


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
