"""Download the public catalog gzip over HTTPS."""

from __future__ import annotations

import tempfile
from pathlib import Path

import requests

from api.catalog.errors import CatalogError
from api.catalog.require_env import require_catalog_url

_CHUNK = 1024 * 1024
_TIMEOUT = (10, 300)


def _partial_path(destination: Path) -> Path:
    opened = tempfile.NamedTemporaryFile(
        prefix="catalog-",
        suffix=".sql.gz",
        dir=destination.parent,
        delete=False,
    )
    partial = Path(opened.name)
    opened.close()
    return partial


def _stream_body(response: requests.Response, partial: Path) -> None:
    with partial.open("wb") as out:
        for chunk in response.iter_content(chunk_size=_CHUNK):
            if chunk:
                out.write(chunk)


def _fetch_to_partial(catalog_url: str, partial: Path) -> None:
    try:
        with requests.get(catalog_url, timeout=_TIMEOUT, stream=True) as response:
            response.raise_for_status()
            _stream_body(response, partial)
    except requests.RequestException as exc:
        partial.unlink(missing_ok=True)
        raise CatalogError(f"Could not download catalog from {catalog_url}: {exc}") from exc
    except OSError as exc:
        partial.unlink(missing_ok=True)
        raise CatalogError(f"Could not write catalog download: {exc}") from exc


def download_catalog(path: Path, *, url: str | None = None) -> Path:
    """GET ``JUZI_CATALOG_URL`` (or ``url``) into ``path``."""
    destination = path.expanduser()
    if not destination.is_absolute():
        destination = Path.cwd() / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    catalog_url = url or require_catalog_url()
    partial = _partial_path(destination)
    _fetch_to_partial(catalog_url, partial)
    partial.replace(destination)
    return destination
