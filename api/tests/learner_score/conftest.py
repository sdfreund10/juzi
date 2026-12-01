from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.learner_score_support import _make_user

User = get_user_model()


@pytest.fixture
def user(db) -> User:
    return _make_user(email="alice@example.com", password="s3cret-alice")


@pytest.fixture
def other_user(db) -> User:
    return _make_user(email="bob@example.com", password="s3cret-bob")


@pytest.fixture
def client() -> APIClient:
    return APIClient(enforce_csrf_checks=True)
