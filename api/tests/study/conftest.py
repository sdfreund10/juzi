from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.models import Category, Learner, Word
from api.tests.helpers.study_support import _link, _make_user

User = get_user_model()


@pytest.fixture
def user(db) -> User:
    user = _make_user(email="alice@example.com", password="s3cret-alice")
    Learner.objects.create(
        user=user,
        proficiency_level=Learner.ProficiencyLevel.NOVICE,
    )
    return user


@pytest.fixture
def client() -> APIClient:
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def topic_food(db) -> Category:
    return Category.objects.create(name="Food, Cooking & Dining")


@pytest.fixture
def hsk_one(db) -> Category:
    return Category.objects.create(name="HSK 1")


@pytest.fixture
def seeded_words(topic_food: Category, hsk_one: Category) -> dict[str, Word]:
    novice = Word.objects.create(
        chinese="愛",
        simplified="爱",
        pinyin="ài",
        english_basic="to love",
        hsk_level=1,
        example_sentence_traditional="我愛喝茶。",
        example_sentence_pinyin="Wǒ ài hē chá.",
        example_sentence_english="I like to drink tea.",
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
    expert = Word.objects.create(
        chinese="專家",
        simplified="专家",
        pinyin="zhuānjiā",
        english_basic="expert",
        hsk_level=7,
    )
    for word in (novice, intermediate, advanced, expert):
        _link(word, topic_food)
        _link(word, hsk_one)
    return {
        "novice": novice,
        "intermediate": intermediate,
        "advanced": advanced,
        "expert": expert,
    }
