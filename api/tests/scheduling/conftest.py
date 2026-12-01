from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.models import Category, Learner, Word, WordCategory
from api.tests.helpers.scheduling_support import _make_user

User = get_user_model()


@pytest.fixture
def user(db) -> User:
    user = _make_user(email="alice@example.com")
    Learner.objects.create(
        user=user,
        proficiency_level=Learner.ProficiencyLevel.NOVICE,
    )
    return user


@pytest.fixture
def client() -> APIClient:
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def topic(db) -> Category:
    return Category.objects.create(name="Food, Cooking & Dining")


@pytest.fixture
def words(topic: Category) -> dict[str, Word]:
    novice = Word.objects.create(
        chinese="愛",
        simplified="爱",
        pinyin="ài",
        english_basic="to love",
        hsk_level=1,
    )
    intermediate = Word.objects.create(
        chinese="圖書館",
        simplified="图书馆",
        pinyin="túshūguǎn",
        english_basic="library",
        hsk_level=4,
    )
    advanced = Word.objects.create(
        chinese="抽象",
        simplified="抽象",
        pinyin="chōuxiàng",
        english_basic="abstract",
        hsk_level=6,
    )
    for word in (novice, intermediate, advanced):
        WordCategory.objects.create(word=word, category=topic)
    return {
        "novice": novice,
        "intermediate": intermediate,
        "advanced": advanced,
    }
