"""Shared OpenRouter client and chat-schema helpers.

App code posts through ``post_json``. The card-prep scripts import the schema
helpers and send their own requests, because they run without Django.
"""

from api.services.openrouter.client import OPENROUTER_URL as OPENROUTER_URL
from api.services.openrouter.client import post_json as post_json
from api.services.openrouter.client import require_openrouter_key as require_openrouter_key
from api.services.openrouter.errors import OpenRouterError as OpenRouterError
from api.services.openrouter.errors import OpenRouterKeyMissing as OpenRouterKeyMissing
from api.services.openrouter.errors import OpenRouterRequestFailed as OpenRouterRequestFailed
from api.services.openrouter.errors import OpenRouterResponseInvalid as OpenRouterResponseInvalid
from api.services.openrouter.errors import OpenRouterTimeout as OpenRouterTimeout
from api.services.openrouter.schema import (
    EXAMPLE_SENTENCE_PROPERTIES as EXAMPLE_SENTENCE_PROPERTIES,
)
from api.services.openrouter.schema import example_sentence_schema as example_sentence_schema
from api.services.openrouter.schema import parse_chat_json as parse_chat_json
from api.services.openrouter.schema import strict_json_schema as strict_json_schema
