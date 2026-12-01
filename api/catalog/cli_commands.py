"""Catalog CLI command handlers."""

from __future__ import annotations

import argparse
import sys

from api.catalog.download import download_catalog
from api.catalog.dump_sql import dump_catalog_sql
from api.catalog.env_files import (
    default_env_for_dump,
    default_env_for_pull,
    load_env_file,
)
from api.catalog.load import load_catalog


def dump_sql(args: argparse.Namespace) -> None:
    load_env_file(default_env_for_dump())
    path = dump_catalog_sql(output=args.output)
    sys.stdout.write(f"Wrote {path}\n")


def download(args: argparse.Namespace) -> None:
    load_env_file(default_env_for_pull())
    path = download_catalog(args.output)
    sys.stdout.write(f"Downloaded {path}\n")


def load(args: argparse.Namespace) -> None:
    load_env_file(default_env_for_pull())
    load_catalog(args.file, assume_yes=args.yes)
    sys.stdout.write("Catalog loaded.\n")


def pull(args: argparse.Namespace) -> None:
    load_env_file(default_env_for_pull())
    path = download_catalog(args.output)
    load_catalog(path, assume_yes=args.yes)
    sys.stdout.write("Catalog loaded.\n")


def command_for(name: str):
    commands = {
        "dump-sql": dump_sql,
        "download": download,
        "load": load,
        "pull": pull,
    }
    return commands.get(name)
