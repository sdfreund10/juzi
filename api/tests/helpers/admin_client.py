from __future__ import annotations

from django.test import Client


def logged_client(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def response_body(response) -> str:
    return response.content.decode()


def assert_ok_body(response) -> str:
    assert response.status_code == 200
    return response_body(response)
