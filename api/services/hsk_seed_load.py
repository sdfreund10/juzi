"""Load prepped HSK cards from a local file or remote URL."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests
from django.core.management.base import CommandError

from api.services.hsk_seed_parse import parse_cards
from api.services.hsk_seed_types import CardList

DOWNLOAD_TIMEOUT = (10, 60)


def load_cards(path: Path, url: str | None) -> tuple[CardList, str]:
    """Prefer the local data file, falling back to the configured remote URL."""
    if path.is_file():
        return parse_cards(_read_local_json(path)), str(path)
    if not url:
        raise CommandError(
            f"Cards file not found: {path}. "
            "Set HSK_PREPPED_CARDS_URL or pass --url to use a remote file."
        )
    return parse_cards(_download_json(url)), url


def _read_local_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CommandError(f"Invalid JSON in {path}: {exc}") from exc


def _download_json(url: str) -> Any:
    response = _get_cards_response(url)
    try:
        return response.json()
    except requests.exceptions.JSONDecodeError as exc:
        raise CommandError(f"Remote cards file from {url} is not valid JSON: {exc}") from exc


def _get_cards_response(url: str) -> requests.Response:
    try:
        response = requests.get(url, timeout=DOWNLOAD_TIMEOUT)
    except requests.RequestException as exc:
        raise CommandError(f"Could not download cards from {url}: {exc}") from exc
    try:
        response.raise_for_status()
    except requests.RequestException as exc:
        raise CommandError(f"Could not download cards from {url}: {exc}") from exc
    return response
