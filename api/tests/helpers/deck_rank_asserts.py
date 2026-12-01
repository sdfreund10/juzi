from __future__ import annotations

from api.models import UserWord, Word
from api.services.deck.pick import DECK_PICK_MODEL, SELECTION_TIMEOUT
from api.services.deck.service import PROMPT_EMBED_TIMEOUT
from api.tests.helpers.deck_http import Provider


def _index(table: str, word: Word) -> int:
    return table.index(f"| {word.id} |")


def assert_rank_table_order(
    table: str,
    close_low: Word,
    close_high: Word,
    far_long: Word,
) -> None:
    assert _index(table, close_low) < _index(table, close_high)
    assert _index(table, close_high) < _index(table, far_long)
    assert f"| {close_low.id} | 配偶 | spouse |" in table
    assert "pèi'ǒu" not in table
    assert "UNIQUE EXAMPLE SENTENCE" not in table


def assert_rank_omits_topics(table: str) -> None:
    assert "HSK 1" not in table
    assert "Food, Cooking & Dining" not in table


def assert_pick_timeouts(provider: Provider) -> None:
    assert provider.chat_calls[0]["timeout"] == SELECTION_TIMEOUT
    assert provider.embed_calls[0]["timeout"] == PROMPT_EMBED_TIMEOUT
    assert provider.embed_calls[0]["json"]["input"] == ["talk to their parents"]


def assert_pick_prompt_contract(sent: dict) -> None:
    system_prompt = sent["messages"][0]["content"]
    assert "hsk_level" not in system_prompt
    assert "at most 20" in system_prompt
    assert "short English name" in system_prompt


def assert_pick_model_contract(sent: dict) -> None:
    assert sent["model"] == DECK_PICK_MODEL
    assert sent["provider"] == {"allow_fallbacks": False}
    schema = sent["response_format"]["json_schema"]["schema"]
    assert schema["required"] == ["ids", "name"]


def assert_catalog_unchanged(before: list) -> None:
    assert list(Word.objects.order_by("id").values()) == before
    assert UserWord.objects.count() == 0
