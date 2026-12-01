from __future__ import annotations


def assert_kept_pinyins(cards: list) -> None:
    pinyins = {(card["chinese"], card["pinyin"]) for card in cards}
    assert ("百", "bǎi") in pinyins
    assert ("百", "Bǎi") not in pinyins
    assert ("看", "kān") in pinyins
    assert ("看", "kàn") in pinyins
    assert ("那", "nà") in pinyins


def assert_extra_pinyins(cards: list) -> None:
    pinyins = {(card["chinese"], card["pinyin"]) for card in cards}
    assert ("那", "nuó") in pinyins
    assert ("北京", "Běi jīng") in pinyins
    assert ("姓", "xìng") in pinyins


def assert_polyphone_glosses(cards: list) -> None:
    hundred = next(card for card in cards if card["pinyin"] == "bǎi")
    assert hundred["english_basic"] == "hundred; numerous"
    assert hundred["simplified"] == "百"
    nuo = next(card for card in cards if card["pinyin"] == "nuó")
    assert nuo["english_basic"] == "beautiful"
    xing = next(card for card in cards if card["pinyin"] == "xìng")
    assert xing["english_basic"] == "family name; surname; to be surnamed"


def assert_seeded_love_word(love) -> None:
    assert love.simplified == "爱"
    assert love.english_basic == "to love"
    assert love.example_sentence_traditional == "我愛喝茶。"
    assert love.example_sentence_simplified == "我爱喝茶。"
    assert love.example_sentence_pinyin == "Wǒ ài hē chá."


def assert_seeded_love_example_english(love) -> None:
    assert love.example_sentence_english == "I like to drink tea."
