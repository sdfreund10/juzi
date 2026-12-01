from __future__ import annotations

from pathlib import Path

from api.tests.helpers.hsk_asserts import (
    assert_extra_pinyins,
    assert_kept_pinyins,
    assert_polyphone_glosses,
)
from api.tests.helpers.hsk_build import load_build_module, sample_entries

build = load_build_module()


def test_choose_english_basic_joins_until_limit() -> None:
    joined = build.choose_english_basic(["to see; to look at", "to read"])
    assert joined == "to see; to look at; to read"
    surnames = build.choose_english_basic(["family name", "surname", "to be surnamed"])
    assert surnames == "family name; surname; to be surnamed"
    long = "x" * 200
    assert build.choose_english_basic([long, "y" * 100]) == long
    assert len(build.choose_english_basic(["a" * 300])) == 255


def test_useful_meanings_filters_junk_senses() -> None:
    assert not build.useful_meanings(["surname Bai"], "Bǎi")
    assert build.useful_meanings(["surname", "family name"], "xìng") == [
        "surname",
        "family name",
    ]
    assert build.useful_meanings(["(archaic) many", "beautiful"], "nuó") == ["beautiful"]
    assert build.useful_meanings(["variant of 哪", "that"], "nǎ") == ["that"]


def test_build_cards_drops_surname_and_explodes_polyphones() -> None:
    cards, dropped = build.build_cards_from_entries(sample_entries(), level=1)
    assert dropped == 1
    assert_kept_pinyins(cards)
    assert_extra_pinyins(cards)
    assert_polyphone_glosses(cards)


def test_build_card_data_cli_writes_cards_json(tmp_path: Path) -> None:
    from api.tests.helpers.hsk_build import run_build_cli

    cards = run_build_cli(tmp_path)
    assert len(cards) == 7
