"""setval SQL appended after catalog COPY data."""

from __future__ import annotations


def setval_sql(table: str) -> str:
    return (
        "  PERFORM setval("
        f"pg_get_serial_sequence('{table}', 'id'), "
        f"COALESCE((SELECT MAX(id) FROM {table}), 1), "
        f"(SELECT MAX(id) FROM {table}) IS NOT NULL);\n"
    )


SETVAL = (
    "DO $$\n"
    "BEGIN\n"
    + setval_sql("api_word")
    + setval_sql("api_category")
    + setval_sql("api_wordembedding")
    + setval_sql("word_category")
    + "END $$;\n"
)
