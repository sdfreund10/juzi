from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from api.models import UserWord, Word


@pytest.fixture
def user():
    return get_user_model().objects.create_user(username="undo@example.com", password="test")


@pytest.fixture
def client(user):
    api = APIClient()
    api.force_login(user)
    return api


@pytest.fixture
def progress(user):
    word = Word.objects.create(chinese="字", pinyin="zì", english_basic="character")
    return UserWord.objects.create(
        user=user,
        word=word,
        easy_streak=6,
        easy_count=12,
        due_on=timezone.localdate() - timedelta(days=2),
        last_practiced_at=timezone.now() - timedelta(days=7),
    )
