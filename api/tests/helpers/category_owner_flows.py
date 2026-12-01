from __future__ import annotations

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.tests.helpers.category_owner_seed import (
    seed_hidden_deck,
    seed_list_categories,
)
from api.tests.helpers.category_owner_support import _login


def run_category_list_visibility(client: APIClient) -> None:
    seeded = seed_list_categories()
    _assert_alice_list(client, seeded)
    _assert_bob_list(seeded)


def run_hidden_deck_session(client: APIClient) -> None:
    seeded = seed_hidden_deck()
    _assert_bob_cannot_open(client, seeded)
    _assert_alice_can_open(seeded)


def _assert_alice_list(client, seeded) -> None:
    headers = _login(client, seeded.alice, "s3cret-alice")
    response = client.get(reverse("categories"), **headers)
    assert response.status_code == status.HTTP_200_OK
    rows = {row["id"]: row for row in response.json()}
    assert set(rows) == {seeded.topic.id, *seeded.alice_ids}
    assert rows[seeded.topic.id]["public"] is True
    assert all(rows[deck_id]["public"] is False for deck_id in seeded.alice_ids)


def _assert_bob_list(seeded) -> None:
    client = APIClient(enforce_csrf_checks=True)
    headers = _login(client, seeded.bob, "s3cret-bob")
    response = client.get(reverse("categories"), **headers)
    assert response.status_code == status.HTTP_200_OK
    rows = {row["id"]: row for row in response.json()}
    assert set(rows) == {seeded.topic.id, seeded.bob_deck.id}
    assert rows[seeded.topic.id]["public"] is True
    assert rows[seeded.bob_deck.id]["public"] is False


def _assert_bob_cannot_open(client, seeded) -> None:
    headers = _login(client, seeded.bob, "s3cret-bob")
    hidden = client.post(
        reverse("sessions-create"),
        {"category_id": seeded.deck.id, "difficulties": ["novice"]},
        format="json",
        **headers,
    )
    assert hidden.status_code == status.HTTP_404_NOT_FOUND
    assert hidden.json() == {"detail": "Category not found."}


def _assert_alice_can_open(seeded) -> None:
    client = APIClient(enforce_csrf_checks=True)
    headers = _login(client, seeded.alice, "s3cret-alice")
    opened = client.post(
        reverse("sessions-create"),
        {"category_id": seeded.deck.id, "difficulties": ["novice"]},
        format="json",
        **headers,
    )
    assert opened.status_code == status.HTTP_200_OK
    assert opened.json()["total"] == 1
