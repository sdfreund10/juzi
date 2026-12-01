"""CLI entry for catalog dump, download, load, and pull."""

from __future__ import annotations

import sys

from api.catalog.cli_commands import command_for
from api.catalog.cli_parser import build_parser
from api.catalog.errors import CatalogError


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = command_for(args.command)
    if command is None:
        parser.error(f"unknown command: {args.command}")
    try:
        command(args)
    except CatalogError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    return 0
