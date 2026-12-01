from __future__ import annotations

from django.utils import timezone

from api.models import UserWord, Word


def assert_session_word_ids(body: dict, seeded_words: dict[str, Word]) -> None:
    word_ids = {card["word_id"] for card in body["cards"]}
    assert word_ids == expected_word_ids(seeded_words)
    assert_modes(body)


def expected_word_ids(seeded_words: dict[str, Word]) -> set[int]:
    return {
        seeded_words["novice"].id,
        seeded_words["advanced"].id,
    }


def assert_modes(body: dict) -> None:
    modes = UserWord.Mode.values
    for card in body["cards"]:
        assert card["mode"] in modes


def card_for(body: dict, word: Word) -> dict:
    by_word = {card["word_id"]: card for card in body["cards"]}
    return by_word[word.id]


def assert_novice_card(body: dict, seeded_words: dict[str, Word]) -> None:
    love = card_for(body, seeded_words["novice"])
    assert love["example_chinese"] == "我愛喝茶。"
    assert love["example_pinyin"] == "Wǒ ài hē chá."
    assert love["example_english"] == "I like to drink tea."
    assert love["progress"] == {
        "easy_streak": 0,
        "easy_count": 0,
        "due_on": timezone.localdate().isoformat(),
        "last_practiced_at": None,
    }


def assert_advanced_card(body: dict, seeded_words: dict[str, Word]) -> None:
    library = card_for(body, seeded_words["advanced"])
    assert library["example_chinese"] == ""
    assert library["example_pinyin"] == ""
    assert library["example_english"] == ""
