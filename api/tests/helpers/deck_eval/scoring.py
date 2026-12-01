from __future__ import annotations

from api.tests.helpers.deck_eval.vocab import Card, Row


def cards(rows: tuple[Row, ...]) -> list[Card]:
    return [
        Card(
            card_id=index + 1,
            chinese=chinese,
            pinyin=pinyin,
            english=english,
            hsk_level=(index % 6) + 1,
        )
        for index, (chinese, pinyin, english) in enumerate(rows)
    ]


def score_pick(
    belonging: set[int],
    outsiders: set[int],
    selected: list[int],
) -> tuple[float, float]:
    """Return the share of belonging cards kept, then outsiders left out.

    1.0 is perfect on either rate.
    """
    chosen = set(selected)
    belonging_kept = 1.0 - len(belonging - chosen) / len(belonging)
    outsiders_left_out = len(outsiders - chosen) / len(outsiders)
    return belonging_kept, outsiders_left_out


def name_fits(name: str, prompt: str, hints: tuple[str, ...]) -> bool:
    """A short title that is not the prompt and mentions the situation."""
    title = " ".join(name.split()).casefold()
    source = " ".join(prompt.split()).casefold()
    if not title or title == source or len(title) > 60:
        return False
    return any(hint.casefold() in title for hint in hints)
