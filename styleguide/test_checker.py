from __future__ import annotations

import ast
import textwrap

from styleguide.checker import JuziChecker


def _check(source: str, filename: str) -> list[str]:
    tree = ast.parse(textwrap.dedent(source))
    return [message for _, _, message, _ in JuziChecker(tree, filename=filename).run()]


def test_juz001_flags_hand_rolled_openrouter_shapes() -> None:
    messages = _check(
        """
        URL = "https://openrouter.ai/api/v1/chat/completions"
        SCHEMA = {"type": "json_schema", "json_schema": {"name": "x", "strict": True, "schema": {}}}

        def parse(payload):
            return payload["choices"][0]["message"]["content"]
        """,
        filename="scripts/card_recategorize/analyze.py",
    )
    assert len(messages) == 3
    assert any(msg.startswith("JUZ001") and "OPENROUTER_URL" in msg for msg in messages)
    assert any(msg.startswith("JUZ001") and "strict_json_schema" in msg for msg in messages)
    assert any(msg.startswith("JUZ001") and "parse_chat_json" in msg for msg in messages)


def test_juz001_allows_shared_helpers_and_openrouter_package() -> None:
    clean = _check(
        """
        from api.services.openrouter import OPENROUTER_URL, parse_chat_json, strict_json_schema

        SCHEMA = strict_json_schema("card", {"type": "object"})

        def parse(payload):
            return parse_chat_json(payload)
        """,
        filename="scripts/card_prep/analyze.py",
    )
    assert clean == []

    inside_openrouter = _check(
        """
        URL = "https://openrouter.ai/api/v1/chat/completions"
        SCHEMA = {"type": "json_schema", "json_schema": {"name": "x"}}

        def parse(payload):
            return payload["choices"][0]["message"]["content"]
        """,
        filename="api/services/openrouter/schema.py",
    )
    assert inside_openrouter == []


def test_juz002_flags_direct_requests_post_in_api_app_only() -> None:
    app_hits = _check(
        """
        import requests

        def call_model(url, body):
            return requests.post(url, json=body, timeout=(5, 20))
        """,
        filename="api/services/decks.py",
    )
    assert len(app_hits) == 1
    assert app_hits[0].startswith("JUZ002")
    assert "post_json" in app_hits[0]

    assert (
        _check(
            "import requests\nrequests.post('https://example.com', json={})\n",
            filename="api/services/openrouter/client.py",
        )
        == []
    )
    assert (
        _check(
            "import requests\nrequests.post('https://example.com', json={})\n",
            filename="scripts/card_prep/analyze.py",
        )
        == []
    )
    assert (
        _check(
            "import requests\nrequests.post('https://example.com', json={})\n",
            filename="api/tests/decks/test_sample.py",
        )
        == []
    )
