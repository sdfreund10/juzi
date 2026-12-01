from __future__ import annotations

from api.models import Category, WordCategory
from api.tests.helpers.auth import make_user
from api.tests.helpers.deck_actions import patch_axis_unit, post_deck, store_embedding
from api.tests.helpers.deck_asserts import assert_created, first_chat_message
from api.tests.helpers.deck_http import chat_response
from api.tests.helpers.vectors import vector_at
from api.tests.helpers.words import create_word


def _seed_owned_word():
    bob = make_user(email="bob@example.com", password="s3cret-bob", with_learner=True)
    topic = Category.objects.create(name="Food, Cooking & Dining")
    theirs = Category.objects.create(name="Bob dinner plans", owner=bob)
    word = create_word(chinese="父母", pinyin="fùmǔ", english_basic="parents")
    WordCategory.objects.create(word=word, category=theirs)
    WordCategory.objects.create(word=word, category=topic)
    store_embedding(word, vector_at(0, 1.0))
    return word, topic, theirs


def run_learner_title_case(client, alice, headers) -> None:
    seeded = _seed_owned_word()
    provider, http = patch_axis_unit(chat_response([seeded[0].id]))
    with http:
        response = post_deck(client, headers, {"prompt": "talk to their parents", "size": 20})
    assert_created(response)
    sent = first_chat_message(provider)
    assert f"| {seeded[0].id} | 父母 | parents |" in sent
    assert seeded[1].name not in sent
    assert seeded[2].name not in sent
