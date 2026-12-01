from __future__ import annotations

from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from api.models import Learner, UserWord, Word
from api.services.sessions import (
    _card_from_user_word,
    _study_level_for_proficiency,
)
from api.tests.helpers.scheduling_support import _prefer_zh_to_en

User = get_user_model()


@pytest.mark.parametrize(
    ("proficiency", "hsk_level", "expected_floor"),
    [
        (Learner.ProficiencyLevel.NOVICE, 1, 0),
        (Learner.ProficiencyLevel.NOVICE, 7, 0),
        (Learner.ProficiencyLevel.INTERMEDIATE, 1, 5),
        (Learner.ProficiencyLevel.INTERMEDIATE, 3, 5),
        (Learner.ProficiencyLevel.INTERMEDIATE, 4, 0),
        (Learner.ProficiencyLevel.INTERMEDIATE, 6, 0),
        (Learner.ProficiencyLevel.ADVANCED, 1, 10),
        (Learner.ProficiencyLevel.ADVANCED, 3, 10),
        (Learner.ProficiencyLevel.ADVANCED, 4, 5),
        (Learner.ProficiencyLevel.ADVANCED, 6, 5),
        (Learner.ProficiencyLevel.EXPERT, 1, 10),
        (Learner.ProficiencyLevel.EXPERT, 7, 10),
    ],
)
def test_study_level_for_proficiency(
    proficiency: str,
    hsk_level: int,
    expected_floor: int,
) -> None:
    assert _study_level_for_proficiency(proficiency, hsk_level) == expected_floor


@pytest.mark.django_db
def test_card_from_user_word_novice_only_pinyin_at_zero_easy(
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
        side_effect=_prefer_zh_to_en,
    ):
        card = _card_from_user_word(row, Learner.ProficiencyLevel.NOVICE)
    assert card.mode == UserWord.Mode.PINYIN_TO_EN


@pytest.mark.django_db
def test_card_from_user_word_intermediate_not_zh_to_en_on_hsk_four(
    user: User,
    words: dict[str, Word],
) -> None:
    row = UserWord.objects.create(
        user=user,
        word=words["intermediate"],
        easy_count=0,
        due_on=timezone.localdate(),
    )
    with patch(
        "api.services.sessions.random.choice",
        side_effect=_prefer_zh_to_en,
    ):
        card = _card_from_user_word(row, Learner.ProficiencyLevel.INTERMEDIATE)
    assert card.mode == UserWord.Mode.PINYIN_TO_EN


@pytest.mark.django_db
def test_card_from_user_word_uses_easy_count_when_higher_than_floor(
    user: User,
    words: dict[str, Word],
) -> None:
    row = UserWord.objects.create(
        user=user,
        word=words["intermediate"],
        easy_count=10,
        due_on=timezone.localdate(),
    )
    with patch(
        "api.services.sessions.random.choice",
        side_effect=_prefer_zh_to_en,
    ):
        card = _card_from_user_word(row, Learner.ProficiencyLevel.NOVICE)
    assert card.mode == UserWord.Mode.ZH_TO_EN
