"""CLI for catalog dump, download, load, and pull."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from api.catalog.config import (
    CATALOG_URL_ENV,
    DEFAULT_CATALOG_FILE,
    DEFAULT_DROPLET_ENV,
    DEFAULT_LOCAL_ENV,
    CatalogError,
)
from api.catalog.download import download_catalog
from api.catalog.dump import dump_catalog_sql
from api.catalog.load import load_catalog

_ENV_FILE = "ENV_FILE"


def _load_env_file(path: Path) -> None:
    if not path.is_file():
        raise CatalogError(f"{path} not found.")
    # Keep a non-empty ambient catalog URL if .env only has an empty placeholder.
    prior_catalog = os.environ.get(CATALOG_URL_ENV, "").strip()
    load_dotenv(path, override=True)
    if prior_catalog and not os.environ.get(CATALOG_URL_ENV, "").strip():
        os.environ[CATALOG_URL_ENV] = prior_catalog


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m api.catalog",
        description="Dump, download, and load the shared juzi catalog.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser(
        "dump-sql",
        help="Write shared words, embeddings, and unowned decks to a local gzip.",
    )
    command.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_CATALOG_FILE,
        help=f"Output path (default: {DEFAULT_CATALOG_FILE})",
    )
    command = commands.add_parser(
        "download",
        help=f"Download the public catalog gzip from {CATALOG_URL_ENV}.",
    )
    command.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_CATALOG_FILE,
        help=f"Output path (default: {DEFAULT_CATALOG_FILE})",
    )
    command = commands.add_parser(
        "load",
        help="Load a local gzip into DATABASE_URL (interactive yes; refuses non-local hosts).",
    )
    command.add_argument(
        "file",
        nargs="?",
        type=Path,
        default=DEFAULT_CATALOG_FILE,
        help=f"Local catalog gzip (default: {DEFAULT_CATALOG_FILE})",
    )
    command.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt (or set JUZI_LOAD_CATALOG_YES=1).",
    )
    command = commands.add_parser(
        "pull",
        help="Download then load into the local database.",
    )
    command.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt (or set JUZI_LOAD_CATALOG_YES=1).",
    )
    command.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_CATALOG_FILE,
        help=f"Output path (default: {DEFAULT_CATALOG_FILE})",
    )
    return parser


def _run_dump_sql(args: argparse.Namespace) -> None:
    override = os.environ.get(_ENV_FILE)
    if override:
        env_path = Path(override)
    elif DEFAULT_DROPLET_ENV.is_file():
        env_path = DEFAULT_DROPLET_ENV
    else:
        env_path = DEFAULT_LOCAL_ENV
    _load_env_file(env_path)
    sys.stdout.write(f"Wrote {dump_catalog_sql(output=args.output)}\n")


def _run_download(args: argparse.Namespace) -> None:
    override = os.environ.get(_ENV_FILE)
    env_path = Path(override) if override else DEFAULT_LOCAL_ENV
    _load_env_file(env_path)
    sys.stdout.write(f"Downloaded {download_catalog(args.output)}\n")


def _run_load(args: argparse.Namespace) -> None:
    override = os.environ.get(_ENV_FILE)
    env_path = Path(override) if override else DEFAULT_LOCAL_ENV
    _load_env_file(env_path)
    load_catalog(args.file, assume_yes=args.yes)
    sys.stdout.write("Catalog loaded.\n")


def _run_pull(args: argparse.Namespace) -> None:
    override = os.environ.get(_ENV_FILE)
    env_path = Path(override) if override else DEFAULT_LOCAL_ENV
    _load_env_file(env_path)
    path = download_catalog(args.output)
    load_catalog(path, assume_yes=args.yes)
    sys.stdout.write("Catalog loaded.\n")


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    commands = {
        "dump-sql": _run_dump_sql,
        "download": _run_download,
        "load": _run_load,
        "pull": _run_pull,
    }
    command = commands.get(args.command)
    if command is None:
        parser.error(f"unknown command: {args.command}")
    try:
        command(args)
    except CatalogError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    return 0
