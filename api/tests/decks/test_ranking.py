from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.tests.helpers.auth import login
from api.tests.helpers.deck_actions import KEY
from api.tests.helpers.deck_learner_title import run_learner_title_case
from api.tests.helpers.deck_rank_flow import run_cosine_rank_case

User = get_user_model()


@pytest.mark.django_db
@KEY
def test_cosine_rank_prefers_a_closer_vector_over_a_longer_one(
    client: APIClient,
    alice: User,
) -> None:
    run_cosine_rank_case(client, login(client, alice, "s3cret-alice"))


@pytest.mark.django_db
@KEY
def test_a_learner_deck_title_is_not_sent_as_the_topic(
    client: APIClient,
    alice: User,
) -> None:
    headers = login(client, alice, "s3cret-alice")
    run_learner_title_case(client, alice, headers)
