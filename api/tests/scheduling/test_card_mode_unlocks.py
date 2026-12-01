from __future__ import annotations

from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from api.models import Learner, UserWord, Word
from api.services.sessions import (
    _card_from_user_word,
    _unlocked_modes_for_level,
)
from api.tests.helpers.scheduling_support import _prefer_en_to_zh, _prefer_zh_to_en

User = get_user_model()


@pytest.mark.parametrize(
    ("study_level", "expected"),
    [
        (0, (UserWord.Mode.PINYIN_TO_EN,)),
        (4, (UserWord.Mode.PINYIN_TO_EN,)),
        (5, (UserWord.Mode.PINYIN_TO_EN, UserWord.Mode.EN_TO_ZH)),
        (9, (UserWord.Mode.PINYIN_TO_EN, UserWord.Mode.EN_TO_ZH)),
        (10, (UserWord.Mode.PINYIN_TO_EN, UserWord.Mode.EN_TO_ZH, UserWord.Mode.ZH_TO_EN)),
    ],
)
def test_unlocked_modes_for_level(study_level: int, expected: tuple[str, ...]) -> None:
    assert _unlocked_modes_for_level(study_level) == expected


@pytest.mark.django_db
def test_card_from_user_word_intermediate_unlocks_en_to_zh_on_hsk_one(
    user: User,
    words: dict[str, Word],
) -> None:
    row = UserWord.objects.create(
        user=user,
        word=words["novice"],
        easy_count=0,
        due_on=timezone.localdate(),
    )
    with patch(
        "api.services.sessions.random.choice",
        side_effect=_prefer_en_to_zh,
    ):
        card = _card_from_user_word(row, Learner.ProficiencyLevel.INTERMEDIATE)
    assert card.mode == UserWord.Mode.EN_TO_ZH


@pytest.mark.django_db
def test_card_from_user_word_expert_unlocks_zh_to_en_on_hsk_six(
    user: User,
    words: dict[str, Word],
) -> None:
    row = UserWord.objects.create(
        user=user,
        word=words["advanced"],
        easy_count=0,
        due_on=timezone.localdate(),
    )
    with patch(
        "api.services.sessions.random.choice",
        side_effect=_prefer_zh_to_en,
    ):
        card = _card_from_user_word(row, Learner.ProficiencyLevel.EXPERT)
    assert card.mode == UserWord.Mode.ZH_TO_EN
