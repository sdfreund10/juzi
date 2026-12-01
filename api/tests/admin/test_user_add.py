from __future__ import annotations

import pytest

from api.tests.helpers.admin_client import assert_ok_body, logged_client
from api.tests.helpers.admin_users import create_superuser


@pytest.mark.django_db
def test_admin_user_add_page_renders() -> None:
    client = logged_client(create_superuser())
    body = assert_ok_body(client.get("/admin/auth/user/add/"))
    assert "Password-based authentication" in body
