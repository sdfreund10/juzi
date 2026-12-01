from unittest.mock import patch

import pytest
from django.core.management import call_command

from api.models import WordEmbedding
from api.tests.helpers.embeddings import KEY, create_embed_word, embedding_vectors_response
from api.tests.helpers.vectors import filled_vector


@pytest.mark.django_db
@KEY
def test_embed_words_stores_each_vector_on_its_word() -> None:
    first = create_embed_word(chinese="愛", pinyin="ài", english_basic="to love")
    second = create_embed_word(chinese="茶", pinyin="chá", english_basic="tea")

    with patch(
        "api.services.openrouter.client.requests.post",
        return_value=embedding_vectors_response(
            [filled_vector(0.25), filled_vector(0.75)],
            reverse=True,
        ),
    ):
        call_command("embed_words")

    assert list(WordEmbedding.objects.get(word=first).vector) == filled_vector(0.25)
    assert list(WordEmbedding.objects.get(word=second).vector) == filled_vector(0.75)


@pytest.mark.django_db
@KEY
def test_second_run_skips_unchanged_source_text() -> None:
    create_embed_word()
    with patch(
        "api.services.openrouter.client.requests.post",
        return_value=embedding_vectors_response([filled_vector(0.5)]),
    ) as post:
        call_command("embed_words")
        call_command("embed_words")

    assert post.call_count == 1
    assert WordEmbedding.objects.count() == 1
