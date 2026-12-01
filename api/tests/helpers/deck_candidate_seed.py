from __future__ import annotations

from django.utils import timezone

from api.models import Word
from api.tests.helpers.deck_actions import store_axis_unit, store_embedding
from api.tests.helpers.vectors import vector_at
from api.tests.helpers.words import create_word


def seed_filter_words() -> dict[str, Word]:
    kept = create_word(chinese="留", pinyin="liú", english_basic="to keep")
    stale = create_word(chinese="舊", pinyin="jiù", english_basic="stale")
    other_model = create_word(chinese="模", pinyin="mó", english_basic="model")
    archived = create_word(chinese="檔", pinyin="dàng", english_basic="archived")
    archived.archived_at = timezone.now()
    archived.save(update_fields=["archived_at"])
    zero = create_word(chinese="零", pinyin="líng", english_basic="zero")
    store_axis_unit(kept)
    store_embedding(stale, vector_at(0, 1.0), source_text="Chinese: yesterday")
    store_axis_unit(other_model, model_name="other/model")
    store_axis_unit(archived)
    store_embedding(zero, vector_at(0, 0.0))
    return {
        "kept": kept,
        "stale": stale,
        "other_model": other_model,
        "archived": archived,
        "zero": zero,
    }


def assert_candidate_table(table: str, words: dict[str, Word]) -> None:
    assert f"| {words['kept'].id} |" in table
    assert f"| {words['stale'].id} |" in table
    assert f"| {words['other_model'].id} |" not in table
    assert f"| {words['archived'].id} |" not in table
    assert f"| {words['zero'].id} |" not in table


def seed_numbered_words(count: int = 25) -> list[Word]:
    words = []
    for index in range(count):
        word = create_word(
            chinese=f"字{index}",
            pinyin=f"zi{index}",
            english_basic=f"word {index}",
            hsk_level=(index % 7) + 1,
        )
        store_axis_unit(word)
        words.append(word)
    return words
