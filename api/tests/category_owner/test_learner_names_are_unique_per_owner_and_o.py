from __future__ import annotations

import pytest
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from api.models import Category
from api.tests.helpers.category_owner_flows import (
    run_category_list_visibility,
    run_hidden_deck_session,
)
from api.tests.helpers.category_owner_support import _make_user


@pytest.mark.django_db
def test_learner_names_are_unique_per_owner_and_operator_names_stay_unique() -> None:
    alice = _make_user(email="alice@example.com", password="s3cret-alice")
    bob = _make_user(email="bob@example.com", password="s3cret-bob")
    Category.objects.create(name="Food, Cooking & Dining")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Category.objects.create(name="Food, Cooking & Dining")

    Category.objects.create(name="Food, Cooking & Dining", owner=alice)
    Category.objects.create(name="Food, Cooking & Dining", owner=bob)
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Category.objects.create(name="Food, Cooking & Dining", owner=alice)


@pytest.mark.django_db
def test_category_list_shows_owned_decks_and_shared_topics(client: APIClient) -> None:
    run_category_list_visibility(client)


@pytest.mark.django_db
def test_create_session_hides_another_learners_deck(client: APIClient) -> None:
    run_hidden_deck_session(client)
