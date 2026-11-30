"""Persist a private deck category and its word links."""

from __future__ import annotations

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from api.models import Category, WordCategory

NAME_MAX_LENGTH = 100


def save_deck(user: AbstractBaseUser, name: str, word_ids: list[int]) -> Category:
    with transaction.atomic():
        category = Category.objects.create(name=available_name(user, name), owner=user)
        WordCategory.objects.bulk_create(
            [WordCategory(word_id=word_id, category=category) for word_id in word_ids]
        )
    return category


def available_name(user: AbstractBaseUser, base: str) -> str:
    if not name_taken(user, base):
        return base
    number = 2
    while True:
        suffix = f" {number}"
        trimmed = base[: NAME_MAX_LENGTH - len(suffix)]
        candidate = f"{trimmed}{suffix}"
        if not name_taken(user, candidate):
            return candidate
        number += 1


def name_taken(user: AbstractBaseUser, name: str) -> bool:
    return Category.objects.filter(owner=user, name__iexact=name).exists()
