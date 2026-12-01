"""Word table COPY fragments for catalog dump."""

from __future__ import annotations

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
