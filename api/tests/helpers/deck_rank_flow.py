from __future__ import annotations

from api.tests.helpers.deck_actions import patch_axis_unit, post_deck
from api.tests.helpers.deck_asserts import assert_created
from api.tests.helpers.deck_http import chat_response
from api.tests.helpers.deck_rank_asserts import (
    assert_catalog_unchanged,
    assert_pick_model_contract,
    assert_pick_prompt_contract,
    assert_pick_timeouts,
    assert_rank_omits_topics,
    assert_rank_table_order,
)
from api.tests.helpers.deck_rank_seed import seed_rank_catalog


def _assert_rank_response(provider, catalog) -> None:
    sent = provider.chat_calls[0]["json"]
    table = sent["messages"][1]["content"]
    assert_rank_table_order(table, catalog[0], catalog[2], catalog[1])
    assert_rank_omits_topics(table)
    assert_pick_prompt_contract(sent)
    assert_pick_model_contract(sent)
    assert_pick_timeouts(provider)
    assert_catalog_unchanged(catalog[3])


def _post_rank(client, headers, catalog):
    ids = [catalog[0].id, catalog[2].id]
    provider, http = patch_axis_unit(chat_response(ids))
    with http:
        response = post_deck(client, headers, {"prompt": "talk to their parents", "size": 20})
    return provider, response


def run_cosine_rank_case(client, headers) -> None:
    catalog = seed_rank_catalog()
    provider, response = _post_rank(client, headers, catalog)
    assert_created(response)
    _assert_rank_response(provider, catalog)
