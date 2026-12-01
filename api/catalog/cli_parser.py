"""Argument parser for the catalog CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from api.catalog.paths import CATALOG_URL_ENV, DEFAULT_CATALOG_FILE


def add_file_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "file",
        nargs="?",
        type=Path,
        default=DEFAULT_CATALOG_FILE,
        help=f"Local catalog gzip (default: {DEFAULT_CATALOG_FILE})",
    )


def add_output_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_CATALOG_FILE,
        help=f"Output path (default: {DEFAULT_CATALOG_FILE})",
    )


def add_yes_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt (or set JUZI_LOAD_CATALOG_YES=1).",
    )


def add_dump_and_download(commands: argparse._SubParsersAction) -> None:
    dump_sql = commands.add_parser(
        "dump-sql",
        help="Write shared words, embeddings, and unowned decks to a local gzip.",
    )
    add_output_arg(dump_sql)
    download = commands.add_parser(
        "download",
        help=f"Download the public catalog gzip from {CATALOG_URL_ENV}.",
    )
    add_output_arg(download)


def add_load_and_pull(commands: argparse._SubParsersAction) -> None:
    load = commands.add_parser(
        "load",
        help="Load a local gzip into DATABASE_URL (interactive yes; refuses non-local hosts).",
    )
    add_file_arg(load)
    add_yes_arg(load)
    pull = commands.add_parser(
        "pull",
        help="Download then load into the local database.",
    )
    add_yes_arg(pull)
    add_output_arg(pull)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m api.catalog",
        description="Dump, download, and load the shared juzi catalog.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    add_dump_and_download(commands)
    add_load_and_pull(commands)
    return parser
