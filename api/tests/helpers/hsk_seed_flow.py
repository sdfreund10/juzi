from __future__ import annotations

import json
from pathlib import Path

from django.core.management import call_command

from api.models import Category, Word, WordCategory
from api.tests.helpers.hsk_asserts import (
    assert_seeded_love_example_english,
    assert_seeded_love_word,
)


def seed_love_and_brother(path: Path, cards: list) -> Word:
    path.write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
    call_command("seed_hsk", "--file", str(path))
    assert Category.objects.filter(name="HSK 1").exists()
    assert Category.objects.filter(name="HSK 2").exists()
    love = Word.objects.get(chinese="愛", pinyin="ài")
    assert_seeded_love_word(love)
    assert_seeded_love_example_english(love)
    assert WordCategory.objects.filter(word=love, category__name="HSK 1").exists()
    return love
