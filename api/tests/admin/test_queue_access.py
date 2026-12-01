from __future__ import annotations

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from api.tests.helpers.admin_client import assert_ok_body, logged_client
from api.tests.helpers.admin_users import (
    staff_with_word_view,
    staff_without_word_perms,
)
from api.tests.helpers.admin_words import FLAGGED_QUEUE, seed_flag_queue_words


def _assert_login_redirect(response) -> None:
    assert response.status_code == 302
    assert "/admin/login/" in response["Location"]


@pytest.mark.django_db
def test_admin_index_shows_flagged_queue_link_for_word_viewers() -> None:
    body = assert_ok_body(logged_client(staff_with_word_view()).get("/admin/"))
    assert "Flagged words" in body
    assert FLAGGED_QUEUE in body or "/admin/api/word/?flag_status=flagged" in body


@pytest.mark.django_db
def test_admin_index_hides_flagged_queue_link_without_word_permission() -> None:
    body = assert_ok_body(logged_client(staff_without_word_perms()).get("/admin/"))
    assert "Flagged words" not in body
    assert "flag_status=flagged" not in body


@pytest.mark.django_db
def test_word_queue_allows_staff_with_view_permission() -> None:
    words = seed_flag_queue_words()
    client = logged_client(staff_with_word_view())
    assert client.get(FLAGGED_QUEUE).status_code == 200
    change = client.get(reverse("admin:api_word_change", args=[words["flagged"].pk]))
    assert change.status_code == 200


@pytest.mark.django_db
def test_word_queue_forbids_staff_without_word_permission() -> None:
    words = seed_flag_queue_words()
    client = logged_client(staff_without_word_perms())
    assert client.get(FLAGGED_QUEUE).status_code == 403
    change = client.get(reverse("admin:api_word_change", args=[words["flagged"].pk]))
    assert change.status_code == 403


@pytest.mark.django_db
def test_word_queue_redirects_anonymous_and_non_staff() -> None:
    from django.test import Client

    words = seed_flag_queue_words()
    learner = User.objects.create_user(
        "learner@test.com",
        "learner@test.com",
        "local-test-password",
    )
    client = Client()
    change_url = reverse("admin:api_word_change", args=[words["flagged"].pk])
    _assert_login_redirect(client.get(FLAGGED_QUEUE))
    _assert_login_redirect(client.get(change_url))
    client.force_login(learner)
    _assert_login_redirect(client.get(FLAGGED_QUEUE))
    _assert_login_redirect(client.get(change_url))
