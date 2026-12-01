"""Write the shared catalog to a local gzip SQL file."""

from __future__ import annotations

import gzip
import tempfile
from pathlib import Path

import psycopg

from api.catalog.config import CatalogError, require_database_url

# flagged_by_id is null so the file has no user foreign key.
WORD_COLUMNS = """id, chinese, simplified, pinyin, english_basic, hsk_level,
example_sentence_traditional, example_sentence_simplified,
example_sentence_pinyin, example_sentence_english,
flagged_by_id, flag_reason, archived_at"""

WORD_QUERY = """
SELECT
  id,
  chinese,
  simplified,
  pinyin,
  english_basic,
  hsk_level,
  example_sentence_traditional,
  example_sentence_simplified,
  example_sentence_pinyin,
  example_sentence_english,
  NULL::integer,
  flag_reason,
  archived_at
FROM api_word
ORDER BY id
"""

CATEGORY_COLUMNS = "id, name, owner_id"
CATEGORY_QUERY = """
SELECT id, name, owner_id
FROM api_category
WHERE owner_id IS NULL
ORDER BY id
"""

EMBEDDING_COLUMNS = "id, word_id, model_name, source_text, vector, updated_at"
EMBEDDING_QUERY = """
SELECT id, word_id, model_name, source_text, vector, updated_at
FROM api_wordembedding
ORDER BY id
"""

LINK_COLUMNS = "id, word_id, category_id"
LINK_QUERY = """
SELECT word_category.id, word_category.word_id, word_category.category_id
FROM word_category
JOIN api_category ON api_category.id = word_category.category_id
WHERE api_category.owner_id IS NULL
ORDER BY word_category.id
"""

SETVAL = (
    "DO $$\n"
    "BEGIN\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('api_word', 'id'), "
    "COALESCE((SELECT MAX(id) FROM api_word), 1), "
    "(SELECT MAX(id) FROM api_word) IS NOT NULL);\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('api_category', 'id'), "
    "COALESCE((SELECT MAX(id) FROM api_category), 1), "
    "(SELECT MAX(id) FROM api_category) IS NOT NULL);\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('api_wordembedding', 'id'), "
    "COALESCE((SELECT MAX(id) FROM api_wordembedding), 1), "
    "(SELECT MAX(id) FROM api_wordembedding) IS NOT NULL);\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('word_category', 'id'), "
    "COALESCE((SELECT MAX(id) FROM word_category), 1), "
    "(SELECT MAX(id) FROM word_category) IS NOT NULL);\n"
    "END $$;\n"
)


def _copy_table(
    cursor: psycopg.Cursor,
    out,
    table: str,
    columns: str,
    query: str,
) -> None:
    flat_columns = " ".join(columns.split())
    header = f"COPY {table} ({flat_columns}) FROM STDIN;\n"
    out.write(header.encode())
    with cursor.copy(f"COPY ({query}) TO STDOUT") as copy:
        for chunk in copy:
            out.write(chunk)
    out.write(bytes((92, 46, 10)))


def write_catalog_sql(database_url: str, out) -> None:
    """Write uncompressed catalog SQL (COPY + setval) to a binary file object."""
    out.write(b"-- juzi catalog dump. Shared words, embeddings, and unowned categories.\n")
    with psycopg.connect(
        database_url,
        options="-c client_encoding=UTF8 -c DateStyle=ISO,MDY",
    ) as conn:
        # One snapshot for every COPY so words/embeddings/links stay consistent.
        conn.read_only = True
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        with conn.transaction():
            with conn.cursor() as cursor:
                _copy_table(cursor, out, "api_word", WORD_COLUMNS, WORD_QUERY)
                _copy_table(cursor, out, "api_category", CATEGORY_COLUMNS, CATEGORY_QUERY)
                _copy_table(
                    cursor,
                    out,
                    "api_wordembedding",
                    EMBEDDING_COLUMNS,
                    EMBEDDING_QUERY,
                )
                _copy_table(cursor, out, "word_category", LINK_COLUMNS, LINK_QUERY)
    out.write(SETVAL.encode())


def dump_catalog_sql(*, output: Path, database_url: str | None = None) -> Path:
    """Dump the catalog to ``output`` (gzip). Returns the path written."""
    url = database_url or require_database_url()
    destination = output.expanduser()
    if not destination.is_absolute():
        destination = Path.cwd() / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Write beside the destination, then replace, so a failed dump does not
    # leave a partial catalog.sql.gz.
    opened = tempfile.NamedTemporaryFile(
        prefix="catalog-",
        suffix=".sql.gz",
        dir=destination.parent,
        delete=False,
    )
    partial = Path(opened.name)
    opened.close()
    try:
        with gzip.GzipFile(filename=str(partial), mode="wb", mtime=0) as gz:
            write_catalog_sql(url, gz)
    except CatalogError:
        partial.unlink(missing_ok=True)
        raise
    except Exception as exc:
        partial.unlink(missing_ok=True)
        raise CatalogError(f"Could not dump the catalog: {exc}") from exc
    partial.replace(destination)
    return destination
