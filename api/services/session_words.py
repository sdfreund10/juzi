"""Load active catalog words and due UserWord rows for a session."""

from __future__ import annotations

from datetime import date

from django.contrib.auth.models import AbstractBaseUser
from django.db import models

from api.models import Category, UserWord, Word
from api.services.difficulty import hsk_levels_for_difficulties


class EmptySessionError(Exception):
    """No due cards match the requested category and difficulty filters."""


def active_words(category: Category, difficulties: list[str]) -> list[Word]:
    levels = hsk_levels_for_difficulties(difficulties)
    queryset = Word.objects.active().filter(categories=category)
    words = list(queryset.filter(hsk_level__in=levels).distinct())
    if not words:
        raise EmptySessionError()
    return words


def due_user_words(
    user: AbstractBaseUser,
    words: list[Word],
    today: date,
) -> list[UserWord]:
    word_ids = [word.id for word in words]
    due_filter = models.Q(due_on__isnull=True) | models.Q(due_on__lte=today)
    due_rows = list(
        UserWord.objects.filter(user=user, word_id__in=word_ids)
        .filter(due_filter)
        .select_related("word")
    )
    if not due_rows:
        raise EmptySessionError()
    return due_rows


def ensure_user_words(
    *,
    user: AbstractBaseUser,
    words: list[Word],
    as_of: date,
) -> None:
    if not words:
        return
    existing_ids = set(
        UserWord.objects.filter(
            user=user,
            word_id__in=[word.id for word in words],
        ).values_list("word_id", flat=True)
    )
    missing = [
        UserWord(user=user, word=word, due_on=as_of)
        for word in words
        if word.id not in existing_ids
    ]
    if missing:
        # Concurrent session builds can race on the same missing words; ignore
        # uniqueness conflicts so both requests still succeed.
        UserWord.objects.bulk_create(missing, ignore_conflicts=True)
