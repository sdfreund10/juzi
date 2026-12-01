from __future__ import annotations

import json
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from api.models import Word, WordCategory
from api.services.hsk_seed.parse import parse_cards


def test_parse_cards_rejects_boolean_hsk_level() -> None:
    """bool is an int subclass; JSON true must not become level 1 / 'HSK True'."""
    with pytest.raises(CommandError, match="hsk_level must be an integer"):
        parse_cards(
            [
                {
                    "hsk_level": True,
                    "chinese": "愛",
                    "simplified": "爱",
                    "pinyin": "ài",
                    "english_basic": "to love",
                },
            ],
        )


@pytest.mark.django_db
def test_seed_hsk_from_cards_file(tmp_path: Path) -> None:
    cards = [
        {
            "hsk_level": 1,
            "simplified": "爱",
            "chinese": "愛",
            "pinyin": "ài",
            "english_basic": "to love",
            "example_sentence_traditional": "我愛喝茶。",
            "example_sentence_simplified": "我爱喝茶。",
            "example_sentence_pinyin": "Wǒ ài hē chá.",
            "example_sentence_english": "I like to drink tea.",
        },
        {
            "hsk_level": 2,
            "simplified": "哥哥",
            "chinese": "哥哥",
            "pinyin": "gē ge",
            "english_basic": "older brother",
        },
    ]
    path = tmp_path / "cards.json"
    from api.tests.helpers.hsk_seed_flow import seed_love_and_brother

    love = seed_love_and_brother(path, cards)
    brother = Word.objects.get(chinese="哥哥", pinyin="gē ge")
    assert brother.example_sentence_traditional == ""
    assert WordCategory.objects.filter(word=brother, category__name="HSK 2").exists()
    cards[0]["example_sentence_english"] = "I love drinking tea."
    path.write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
    call_command("seed_hsk", "--file", str(path))
    assert Word.objects.count() == 2
    assert WordCategory.objects.count() == 2
    love.refresh_from_db()
    assert love.example_sentence_english == "I love drinking tea."


@pytest.mark.django_db
def test_seed_hsk_preserves_archived_at(tmp_path: Path) -> None:
    cards = [
        {
            "hsk_level": 1,
            "simplified": "爱",
            "chinese": "愛",
            "pinyin": "ài",
            "english_basic": "to love",
            "example_sentence_traditional": "",
            "example_sentence_simplified": "",
            "example_sentence_pinyin": "",
            "example_sentence_english": "",
        },
    ]
    path = tmp_path / "cards.json"
    path.write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
    call_command("seed_hsk", "--file", str(path))
    love = Word.objects.get(chinese="愛", pinyin="ài")
    archived_at = timezone.now()
    love.archived_at = archived_at
    love.save(update_fields=["archived_at"])
    cards[0]["english_basic"] = "to love (updated)"
    path.write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
    call_command("seed_hsk", "--file", str(path))
    love.refresh_from_db()
    assert love.english_basic == "to love (updated)"
    assert love.archived_at == archived_at
    assert Word.objects.filter(chinese="愛", pinyin="ài").count() == 1
