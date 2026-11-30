"""Shared aliases for HSK seed helpers."""

from __future__ import annotations

from typing import Any

from api.models import Word

type CardRow = dict[str, Any]
type CardList = list[CardRow]
type WordKey = tuple[str, str]
type CardsByKey = dict[WordKey, CardRow]
type NamesByKey = dict[WordKey, set[str]]
type WordsByKey = dict[WordKey, Word]
