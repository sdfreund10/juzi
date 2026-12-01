from unittest.mock import patch

import pytest
import requests
from django.urls import reverse

from api.models import WordEmbedding
from api.services.embeddings import EMBEDDING_MODEL, embedding_source_text
from api.tests.helpers.embedding_admin_flows import run_unrelated_field_and_archive
from api.tests.helpers.embedding_admin_support import (
    KEY,
    _client,
    _embedding_response,
    _form,
    _vector,
    _word,
)


@pytest.mark.django_db
@KEY
def test_saving_a_source_field_refreshes_that_word() -> None:
    word = _word()
    WordEmbedding.objects.create(
        word=word,
        model_name=EMBEDDING_MODEL,
        source_text=embedding_source_text(word),
        vector=_vector(0.25),
    )
    client = _client()

    with patch(
        "api.services.openrouter.client.requests.post",
        return_value=_embedding_response(),
    ) as post:
        response = client.post(
            reverse("admin:api_word_change", args=[word.pk]),
            {**_form(word, english_basic="to adore"), "_save": "Save"},
        )

    assert response.status_code == 302
    assert post.call_count == 1
    stored = WordEmbedding.objects.get(word=word)
    assert list(stored.vector) == _vector(0.75)
    assert "Meaning: to adore" in stored.source_text


@pytest.mark.django_db
@KEY
def test_unrelated_field_and_archive_do_not_call_the_provider() -> None:
    run_unrelated_field_and_archive()


@pytest.mark.django_db
@KEY
def test_failed_embed_keeps_the_saved_word_and_the_old_vector() -> None:
    word = _word()
    original = embedding_source_text(word)
    WordEmbedding.objects.create(
        word=word,
        model_name=EMBEDDING_MODEL,
        source_text=original,
        vector=_vector(0.25),
    )
    client = _client()

    with patch("api.services.openrouter.client.requests.post", side_effect=requests.Timeout):
        response = client.post(
            reverse("admin:api_word_change", args=[word.pk]),
            {**_form(word, english_basic="to adore"), "_save": "Save"},
        )

    assert response.status_code == 302
    word.refresh_from_db()
    assert word.english_basic == "to adore"
    stored = WordEmbedding.objects.get(word=word)
    assert stored.source_text == original
    assert list(stored.vector) == _vector(0.25)
