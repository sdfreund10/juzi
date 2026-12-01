"""Map a UserWord row into a study SessionCard with an unlocked mode."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime

from api.models import Learner, UserWord
from api.services.session_unlock import study_level_for_proficiency, unlocked_modes_for_level


@dataclass(frozen=True)
class SessionCard:
    word_id: int
    mode: str
    answer_chinese: str
    answer_pinyin: str
    answer_english: str
    example_chinese: str
    example_pinyin: str
    example_english: str
    easy_streak: int
    easy_count: int
    due_on: date | None
    last_practiced_at: datetime | None


def card_from_user_word(
    user_word: UserWord,
    proficiency: Learner.ProficiencyLevel | None,
) -> SessionCard:
    word = user_word.word
    study_level = max(
        study_level_for_proficiency(proficiency, user_word.word.hsk_level),
        user_word.easy_count,
    )
    mode = random.choice(unlocked_modes_for_level(study_level))
    return SessionCard(
        word_id=word.id,
        mode=mode,
        answer_chinese=word.chinese,
        answer_pinyin=word.pinyin,
        answer_english=word.english_basic,
        example_chinese=word.example_sentence_traditional,
        example_pinyin=word.example_sentence_pinyin,
        example_english=word.example_sentence_english,
        easy_streak=user_word.easy_streak,
        easy_count=user_word.easy_count,
        due_on=user_word.due_on,
        last_practiced_at=user_word.last_practiced_at,
    )
