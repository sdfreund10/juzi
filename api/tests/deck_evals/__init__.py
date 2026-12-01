"""Live checks for the deck-pick model.

Each case calls ``select_ids`` and keeps the ids ``saved_ids`` would store.
Nothing is written to the database. The literal system prompt is not read.

A finished pick shows the latency and cost it returns. The scoreboard totals
those. A failed pick is only the error. ``belonging`` is
the share of belonging cards the pick kept. ``outsiders`` is the share of
outsider cards the pick left out. 1.0 is a perfect score on either rate.

A normal pytest run leaves these cases out. Opt in, with the key in the
environment or ``.env``:

    uv run pytest -m deck_eval

Set ``DECK_EVAL_MODEL`` to score a different OpenRouter model than the app default.
"""
