"""HTTP client for OpenRouter chat and embeddings."""

from __future__ import annotations

from typing import Any

import requests
from django.conf import settings

from api.services.openrouter.errors import (
    OpenRouterKeyMissing,
    OpenRouterRequestFailed,
    OpenRouterResponseInvalid,
    OpenRouterTimeout,
)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
HTTP_OK = 200

type RequestTimeout = tuple[float, float]


def require_openrouter_key() -> str:
    key = settings.OPENROUTER_API_KEY.strip()
    if not key:
        raise OpenRouterKeyMissing("OPENROUTER_API_KEY is not set.")
    return key


def _send_post(url: str, body: dict[str, Any], timeout: RequestTimeout) -> requests.Response:
    try:
        return requests.post(
            url,
            headers={"Authorization": f"Bearer {require_openrouter_key()}"},
            json=body,
            timeout=timeout,
        )
    except requests.Timeout as exc:
        raise OpenRouterTimeout("The OpenRouter request timed out.") from exc
    except requests.RequestException as exc:
        raise OpenRouterRequestFailed("The OpenRouter request failed.") from exc


def _decode_json(response: requests.Response) -> Any:
    if response.status_code != HTTP_OK:
        raise OpenRouterRequestFailed("The OpenRouter request failed.")
    try:
        return response.json()
    except ValueError as exc:
        raise OpenRouterResponseInvalid("The OpenRouter response was not JSON.") from exc


def post_json(url: str, body: dict[str, Any], *, timeout: RequestTimeout) -> Any:
    """POST a JSON body and return the decoded JSON.

    Raises an OpenRouterError subclass. Callers turn that into their own error.
    """
    return _decode_json(_send_post(url, body, timeout))
