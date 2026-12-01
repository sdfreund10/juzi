from __future__ import annotations

from django.urls import reverse

from api.models import Word
from api.tests.helpers.admin_client import logged_client, response_body
from api.tests.helpers.admin_unflag import change_url
from api.tests.helpers.admin_users import create_superuser
from api.tests.helpers.admin_words import CHANGE_LIST, seed_flag_queue_words


def assert_hard_delete_disabled() -> None:
    flagged = seed_flag_queue_words()["flagged"]
    client = logged_client(create_superuser())
    change = client.get(change_url(flagged))
    delete = client.get(reverse("admin:api_word_delete", args=[flagged.pk]), follow=False)
    bulk = client.post(
        CHANGE_LIST,
        {"action": "delete_selected", "_selected_action": [flagged.pk]},
        follow=False,
    )
    _assert_no_delete_ui(change, delete, bulk, flagged.pk)


def _assert_no_delete_ui(change, delete, bulk, word_pk) -> None:
    body = response_body(change)
    assert change.status_code == 200
    assert 'value="Delete"' not in body
    assert ">Delete<" not in body
    _assert_delete_blocked(delete, bulk, word_pk)


def _assert_delete_blocked(delete, bulk, word_pk) -> None:
    assert delete.status_code in {403, 302}
    assert bulk.status_code in {200, 302}
    assert Word.objects.filter(pk=word_pk).exists()
