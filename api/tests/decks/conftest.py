from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import csrf_client, make_user

User = get_user_model()


@pytest.fixture
def client() -> APIClient:
    return csrf_client()


@pytest.fixture
def alice() -> User:
    return make_user(email="alice@example.com", password="s3cret-alice", with_learner=True)
