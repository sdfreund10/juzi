"""COPY helpers for catalog dump."""

from __future__ import annotations

import psycopg


def copy_terminator() -> bytes:
    backslash = 92
    dot = 46
    newline = 10
    return bytes((backslash, dot, newline))


def copy_table(
    cursor: psycopg.Cursor,
    out,
    table: str,
    columns: str,
    query: str,
) -> None:
    flat_columns = " ".join(columns.split())
    out.write(f"COPY {table} ({flat_columns}) FROM STDIN;\n".encode())
    with cursor.copy(f"COPY ({query}) TO STDOUT") as copy:
        for chunk in copy:
            out.write(chunk)
    out.write(copy_terminator())
