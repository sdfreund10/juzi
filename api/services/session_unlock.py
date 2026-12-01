"""Derive study-mode unlock level from proficiency and easy_count."""

from __future__ import annotations

from django.conf import settings

from api.models import Learner, UserWord

_EARLY_HSK_MAX = 3


def unlocked_modes_for_level(study_level: int) -> tuple[str, ...]:
    """Derive which study modes are available from word-level easy_count."""
    threshold: int = settings.SCHEDULING_UNLOCK_EASY_COUNT
    modes: list[str] = [UserWord.Mode.PINYIN_TO_EN]
    if study_level >= threshold:
        modes.append(UserWord.Mode.EN_TO_ZH)
    if study_level >= 2 * threshold:
        modes.append(UserWord.Mode.ZH_TO_EN)
    return tuple(modes)


def study_level_for_proficiency(
    proficiency: Learner.ProficiencyLevel | None,
    hsk_level: int,
) -> int:
    if not proficiency:
        return 0

    threshold: int = settings.SCHEDULING_UNLOCK_EASY_COUNT
    early = hsk_level <= _EARLY_HSK_MAX
    levels = {
        Learner.ProficiencyLevel.NOVICE: 0,
        Learner.ProficiencyLevel.INTERMEDIATE: threshold if early else 0,
        Learner.ProficiencyLevel.ADVANCED: threshold * 2 if early else threshold,
        Learner.ProficiencyLevel.EXPERT: threshold * 2,
    }
    return levels.get(proficiency, 0)
