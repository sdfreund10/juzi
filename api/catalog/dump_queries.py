"""Category, embedding, and link COPY fragments for catalog dump."""

from __future__ import annotations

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
