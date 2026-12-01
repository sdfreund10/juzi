from __future__ import annotations

import os

import pytest
from django.conf import settings

from api.tests.helpers.deck_eval.reporter import DeckEvalReporter


def pytest_configure() -> None:
    model = os.environ.get("DECK_EVAL_MODEL", "").strip()
    if model:
        settings.DECK_PICK_MODEL = model


@pytest.fixture(scope="module", autouse=True)
def report_deck_evals(request):
    manager = request.config.pluginmanager
    if not manager.has_plugin("deck-eval-report"):
        manager.register(DeckEvalReporter(), "deck-eval-report")
    yield
