from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.models import Category, Word
from api.tests.helpers.deck_actions import KEY, store_axis_unit
from api.tests.helpers.deck_asserts import (
    assert_created,
    assert_no_categories,
    assert_service_unavailable,
    first_chat_message,
    saved_word_ids,
)
from api.tests.helpers.deck_candidate_seed import (
    assert_candidate_table,
    seed_filter_words,
    seed_numbered_words,
)
from api.tests.helpers.deck_http import chat_response
from api.tests.helpers.deck_post import post_deck_with_chat
from api.tests.helpers.deck_status import assert_no_memberships, assert_unprocessable
from api.tests.helpers.words import create_word

User = get_user_model()


def _expected_collapsed(words: list[Word]) -> list[int]:
    return [word.id for word in reversed(words)][:20]


def _returned_with_duplicate(words: list[Word]) -> list[int]:
    tail = [word.id for word in reversed(words[:-1])]
    return [words[-1].id, words[-1].id, *tail]


@pytest.mark.django_db
@KEY
def test_skipped_rows_never_reach_the_candidate_list(client: APIClient, alice: User) -> None:
    words = seed_filter_words()
    provider, response = post_deck_with_chat(
        client, alice, chat_response([words["kept"].id]), prompt="keep one"
    )
    assert_created(response)
    assert_candidate_table(first_chat_message(provider), words)


@pytest.mark.django_db
@KEY
def test_an_id_outside_the_head_saves_nothing(client: APIClient, alice: User) -> None:
    word = create_word()
    store_axis_unit(word)
    before = list(Word.objects.order_by("id").values())
    provider, response = post_deck_with_chat(
        client, alice, chat_response([word.id, word.id + 1000]), prompt="tea"
    )
    assert_service_unavailable(response)
    assert response.json() == {"detail": "Could not build a deck. Try again."}
    assert_no_categories()
    assert list(Word.objects.order_by("id").values()) == before
    assert provider.chat_calls


@pytest.mark.django_db
@KEY
def test_duplicate_ids_collapse_and_the_list_stops_at_size(
    client: APIClient,
    alice: User,
) -> None:
    words = seed_numbered_words()
    _, response = post_deck_with_chat(
        client,
        alice,
        chat_response(_returned_with_duplicate(words)),
        prompt="a long visit",
    )
    assert_created(response)
    category = Category.objects.get()
    assert category.owner_id == alice.id
    assert saved_word_ids(category) == _expected_collapsed(words)
    assert Word.objects.count() == 25


@pytest.mark.django_db
@KEY
def test_fewer_than_size_still_saves(client: APIClient, alice: User) -> None:
    first = create_word(chinese="一", pinyin="yī", english_basic="one", hsk_level=3)
    second = create_word(chinese="二", pinyin="èr", english_basic="two", hsk_level=6)
    store_axis_unit(first)
    store_axis_unit(second)
    _, response = post_deck_with_chat(
        client, alice, chat_response([second.id, first.id]), prompt="count", size=80
    )
    assert_created(response)
    assert response.json()["name"] == "Parents"
    assert saved_word_ids(Category.objects.get()) == [second.id, first.id]


@pytest.mark.django_db
@KEY
def test_zero_ids_save_nothing(client: APIClient, alice: User) -> None:
    store_axis_unit(create_word())
    _, response = post_deck_with_chat(client, alice, chat_response([]), prompt="nothing close")
    assert_unprocessable(response)
    assert response.json() == {"detail": "No matching words."}
    assert_no_categories()
    assert_no_memberships()
