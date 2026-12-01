from __future__ import annotations

from django.urls import reverse
from rest_framework.test import APIClient

from api.models import Category
from api.tests.helpers.auth import csrf_client, login, make_user
from api.tests.helpers.deck_actions import patch_axis_unit, post_deck, store_axis_unit
from api.tests.helpers.deck_asserts import assert_created
from api.tests.helpers.deck_http import chat_response
from api.tests.helpers.deck_naming import (
    assert_alice_sees_decks,
    assert_bob_sees_only_own,
    build_named_deck,
)
from api.tests.helpers.words import create_word


def _category_ids(api: APIClient, user, password: str) -> set[int]:
    headers = login(api, user, password)
    response = api.get(reverse("categories"), **headers)
    return {row["id"] for row in response.json()}


def _build_three_decks(client, alice, bob, word_id: int):
    first = build_named_deck(
        client, alice, password="s3cret-alice", prompt="  talk to their parents", word_id=word_id
    )
    second = build_named_deck(
        csrf_client(),
        alice,
        password="s3cret-alice",
        prompt="talk to their parents",
        word_id=word_id,
    )
    other = build_named_deck(
        csrf_client(),
        bob,
        password="s3cret-bob",
        prompt="talk to their parents",
        word_id=word_id,
    )
    return first, second, other


def _assert_lower_suffix(alice, word_id: int) -> None:
    lower_client = csrf_client()
    _, http = patch_axis_unit(chat_response([word_id], name="talk to parents"))
    with http:
        lower = post_deck(
            lower_client,
            login(lower_client, alice, "s3cret-alice"),
            {"prompt": "talk to their parents", "size": 20},
        )
    assert_created(lower)
    assert lower.json()["name"] == "talk to parents 3"


def _assert_visibility(alice, bob, decks, topic_id: int) -> None:
    first, second, other = decks
    assert_alice_sees_decks(
        _category_ids(csrf_client(), alice, "s3cret-alice"),
        first_id=first["id"],
        second_id=second["id"],
        topic_id=topic_id,
    )
    assert_bob_sees_only_own(
        _category_ids(csrf_client(), bob, "s3cret-bob"),
        other_id=other["id"],
        topic_id=topic_id,
        hidden={first["id"], second["id"]},
    )


def run_suffix_visibility_case(client, alice) -> None:
    bob = make_user(email="bob@example.com", password="s3cret-bob", with_learner=True)
    topic = Category.objects.create(name="Food, Cooking & Dining")
    word = create_word()
    store_axis_unit(word)
    decks = _build_three_decks(client, alice, bob, word.id)
    names = [deck["name"] for deck in decks]
    assert names == ["Talk to parents", "Talk to parents 2", "Talk to parents"]
    _assert_lower_suffix(alice, word.id)
    _assert_visibility(alice, bob, decks, topic.id)


def _collect_titles(client, headers, word_id: int, title: str) -> list[str]:
    names = []
    for _ in range(2):
        _, http = patch_axis_unit(chat_response([word_id], name=title))
        with http:
            response = post_deck(client, headers, {"prompt": "a long visit", "size": 60})
        assert_created(response)
        names.append(response.json()["name"])
    return names


def run_long_title_case(client, alice) -> None:
    word = create_word()
    store_axis_unit(word)
    names = _collect_titles(
        client,
        login(client, alice, "s3cret-alice"),
        word.id,
        "n" * 120,
    )
    assert names[0] == "n" * 100
    suffix = "{} 2".format("n" * 98)
    assert names[1] == suffix
    assert len(names[1]) == 100
