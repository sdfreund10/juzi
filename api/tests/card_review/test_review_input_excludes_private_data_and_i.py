import json
from unittest.mock import patch

import pytest
import requests
from django.test import override_settings

from api.services.card_review import (
    REVIEW_MODEL,
    CardReviewFailed,
    review_card,
)
from api.services.card_review_schema import (
    DICTIONARY_FIELDS,
    OUTPUT_SCHEMA,
    CardReviewResponseSerializer,
)
from api.tests.helpers.card_review_analysis import (
    run_change_form_analysis_visibility,
)
from api.tests.helpers.card_review_privacy import (
    run_review_input_privacy,
)
from api.tests.helpers.card_review_support_a import REVIEW_SETTINGS, _word
from api.tests.helpers.card_review_support_b import _openrouter_response, _review_payload


@pytest.mark.django_db
@REVIEW_SETTINGS
def test_review_input_excludes_private_data_and_includes_decks() -> None:
    run_review_input_privacy()


@pytest.mark.django_db
@REVIEW_SETTINGS
@pytest.mark.parametrize(
    ("message_body", "model"),
    [
        ("not-json", REVIEW_MODEL),
        (json.dumps({"verdict": "issues_found"}), REVIEW_MODEL),
        (json.dumps(_review_payload()), "anthropic/claude-other"),
    ],
)
def test_review_card_rejects_invalid_provider_payload(message_body: str, model: str) -> None:
    word = _word()
    with patch(
        "api.services.openrouter.client.requests.post",
        return_value=_openrouter_response(message_body=message_body, model=model),
    ):
        with pytest.raises(CardReviewFailed, match="review"):
            review_card(word)


@pytest.mark.django_db
@REVIEW_SETTINGS
def test_review_card_reports_timeouts_and_provider_errors() -> None:
    word = _word()
    with patch("api.services.openrouter.client.requests.post", side_effect=requests.Timeout):
        with pytest.raises(CardReviewFailed, match="timed out"):
            review_card(word)

    with patch(
        "api.services.openrouter.client.requests.post",
        return_value=_openrouter_response(status_code=503, raw_json={"error": "down"}),
    ):
        with pytest.raises(CardReviewFailed, match="provider"):
            review_card(word)


@pytest.mark.django_db
@override_settings(OPENROUTER_API_KEY="")
def test_missing_api_key_is_not_configured() -> None:
    word = _word()
    with patch("api.services.openrouter.client.requests.post") as mocked_post:
        with pytest.raises(CardReviewFailed, match="not configured"):
            review_card(word)
        mocked_post.assert_not_called()


@pytest.mark.django_db
def test_change_form_offers_analysis_only_to_editors_of_saved_words() -> None:
    run_change_form_analysis_visibility()


def test_review_schema_forbids_dictionary_headword_suggestions() -> None:
    suggestion_schema = OUTPUT_SCHEMA["json_schema"]["schema"]["properties"]["suggestions"]
    serializer = CardReviewResponseSerializer()
    suggestion_fields = set(serializer.fields["suggestions"].fields)
    assert suggestion_schema["additionalProperties"] is False
    assert set(DICTIONARY_FIELDS).isdisjoint(suggestion_schema["properties"])
    assert set(DICTIONARY_FIELDS).isdisjoint(suggestion_fields)
