"""Filter and truncate English glosses for HSK card rows."""

from __future__ import annotations

import re

ENGLISH_BASIC_MAX = 255

_ALWAYS_JUNK_MEANING_RE = re.compile(r"\b(archaic|variant of)\b|\(old\)", re.I)
_SURNAME_MEANING_RE = re.compile(r"\bsurname\b", re.I)


def is_junk_meaning(meaning: str, *, pinyin_capitalized: bool) -> bool:
    if _ALWAYS_JUNK_MEANING_RE.search(meaning):
        return True
    # "surname Bai" is a reading label; "surname" as a gloss (姓) is useful.
    if pinyin_capitalized and _SURNAME_MEANING_RE.search(meaning):
        return True
    return False


def useful_meanings(meanings: list[str], pinyin: str) -> list[str]:
    capitalized = bool(pinyin.strip()[:1].isupper())
    return [
        meaning
        for meaning in meanings
        if not is_junk_meaning(meaning, pinyin_capitalized=capitalized)
    ]


def _append_meaning(parts: list[str], size: int, piece: str):
    separator = 2 if parts else 0
    next_size = size + separator + len(piece)
    if next_size <= ENGLISH_BASIC_MAX:
        parts.append(piece)
        return parts, next_size
    return None


def choose_english_basic(meanings: list[str]) -> str:
    """Join useful meanings until the field length limit."""
    parts: list[str] = []
    size = 0
    for meaning in meanings:
        piece = meaning.strip()
        if not piece:
            continue
        updated = _append_meaning(parts, size, piece)
        if updated is not None:
            parts, size = updated
            continue
        if not parts:
            return piece[:ENGLISH_BASIC_MAX]
        break
    return "; ".join(parts)
