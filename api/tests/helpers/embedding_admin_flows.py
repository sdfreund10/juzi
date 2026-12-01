from __future__ import annotations

from unittest.mock import patch

from django.urls import reverse

from api.models import WordEmbedding
from api.services.embeddings import EMBEDDING_MODEL, embedding_source_text
from api.tests.helpers.embedding_admin_support import _client, _form, _vector, _word


def run_unrelated_field_and_archive() -> None:
    word = _seed_embedded_word()
    change_url = reverse("admin:api_word_change", args=[word.pk])
    simplified, archived = _post_unrelated_and_archive(change_url, word)
    _assert_unrelated_archive(word, simplified, archived)


def _seed_embedded_word():
    word = _word()
    WordEmbedding.objects.create(
        word=word,
        model_name=EMBEDDING_MODEL,
        source_text=embedding_source_text(word),
        vector=_vector(0.25),
    )
    return word


def _post_unrelated_and_archive(change_url: str, word):
    client = _client()
    with patch("api.services.openrouter.client.requests.post") as mocked_post:
        simplified = client.post(change_url, {**_form(word, simplified="爱心"), "_save": "Save"})
        word.refresh_from_db()
        archived = client.post(
            change_url,
            {**_form(word, english_basic="to adore"), "_save_and_archive": "Save and archive"},
        )
        mocked_post.assert_not_called()
    return simplified, archived


def _assert_unrelated_archive(word, simplified, archived) -> None:
    assert simplified.status_code == 302
    assert archived.status_code == 302
    word.refresh_from_db()
    assert word.simplified == "爱心"
    assert word.archived_at is not None
    _assert_english_and_vector(word)


def _assert_english_and_vector(word) -> None:
    assert word.english_basic == "to adore"
    assert list(WordEmbedding.objects.get(word=word).vector) == _vector(0.25)
