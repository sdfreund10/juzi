"""Live checks for the deck-pick model.

Each case calls ``_select_ids`` and keeps the ids ``_saved_ids`` would store.
Nothing is written to the database. The literal system prompt is not read.

A finished pick shows the latency and cost it returns. The scoreboard totals
those. A parse or validation failure is only the error. ``belonging`` is
the share of belonging cards the pick kept. ``outsiders`` is the share of
outsider cards the pick left out. 1.0 is a perfect score on either rate.

A normal pytest run leaves these cases out. Opt in, with the key in the
environment or ``.env``:

    uv run pytest -m deck_eval

Set ``DECK_EVAL_MODEL`` to score a different OpenRouter model than the app default.
"""

from __future__ import annotations

import os
import random
from dataclasses import dataclass

import pytest
from django.conf import settings

from api.models import Word
from api.services.decks import (
    DeckUnavailable,
    _deck_chat_model,
    _saved_ids,
    _select_ids,
)

if model := os.environ.get("DECK_EVAL_MODEL", "").strip():
    settings.DECK_PICK_MODEL = model

Row = tuple[str, str, str]


class Card:
    def __init__(
        self,
        *,
        card_id: int,
        chinese: str,
        pinyin: str,
        english: str,
        hsk_level: int,
    ) -> None:
        self.id = card_id
        self.chinese = chinese
        self.pinyin = pinyin
        self.english = english
        self.hsk_level = hsk_level

    def __repr__(self) -> str:
        return f"{self.chinese} {self.english}"


# Short restaurant words, then words that are not about ordering food.
FOOD: tuple[Row, ...] = (
    ("茶", "chá", "tea"),
    ("飯", "fàn", "rice"),
    ("麵", "miàn", "noodles"),
    ("菜", "cài", "vegetable"),
    ("肉", "ròu", "meat"),
    ("魚", "yú", "fish"),
    ("雞", "jī", "chicken"),
    ("湯", "tāng", "soup"),
    ("鹽", "yán", "salt"),
    ("糖", "táng", "sugar"),
    ("油", "yóu", "oil"),
    ("煮", "zhǔ", "to boil"),
    ("炒", "chǎo", "to stir-fry"),
    ("吃", "chī", "to eat"),
    ("喝", "hē", "to drink"),
    ("碗", "wǎn", "bowl"),
    ("筷子", "kuàizi", "chopsticks"),
    ("菜單", "càidān", "menu"),
    ("餓", "è", "hungry"),
    ("味道", "wèidao", "flavor"),
    ("早餐", "zǎocān", "breakfast"),
    ("午餐", "wǔcān", "lunch"),
    ("晚餐", "wǎncān", "dinner"),
    ("水果", "shuǐguǒ", "fruit"),
    ("蘋果", "píngguǒ", "apple"),
    ("水", "shuǐ", "water"),
    ("咖啡", "kāfēi", "coffee"),
    ("甜點", "tiándiǎn", "dessert"),
    ("辣", "là", "spicy"),
    ("新鮮", "xīnxiān", "fresh"),
)

POOR: tuple[Row, ...] = (
    ("飛機", "fēijī", "airplane"),
    ("機場", "jīchǎng", "airport"),
    ("護照", "hùzhào", "passport"),
    ("火車", "huǒchē", "train"),
    ("車票", "chēpiào", "train ticket"),
    ("數學", "shùxué", "mathematics"),
    ("物理", "wùlǐ", "physics"),
    ("化學", "huàxué", "chemistry"),
    ("電腦", "diànnǎo", "computer"),
    ("鍵盤", "jiànpán", "keyboard"),
    ("滑鼠", "huáshǔ", "computer mouse"),
    ("律師", "lǜshī", "lawyer"),
    ("法院", "fǎyuàn", "court"),
    ("法官", "fǎguān", "judge"),
    ("股票", "gǔpiào", "stock share"),
    ("銀行", "yínháng", "bank"),
    ("利息", "lìxī", "interest"),
    ("醫院", "yīyuàn", "hospital"),
    ("手術", "shǒushù", "surgery"),
    ("藥", "yào", "medicine"),
    ("醫生", "yīshēng", "doctor"),
    ("護士", "hùshi", "nurse"),
    ("足球", "zúqiú", "soccer"),
    ("籃球", "lánqiú", "basketball"),
    ("鋼琴", "gāngqín", "piano"),
    ("小提琴", "xiǎotíqín", "violin"),
    ("山", "shān", "mountain"),
    ("海", "hǎi", "ocean"),
    ("天氣", "tiānqì", "weather"),
    ("雲", "yún", "cloud"),
    ("雨", "yǔ", "rain"),
    ("雪", "xuě", "snow"),
    ("電", "diàn", "electricity"),
    ("電池", "diànchí", "battery"),
    ("引擎", "yǐnqíng", "engine"),
    ("輪胎", "lúntāi", "tire"),
    ("橋", "qiáo", "bridge"),
    ("高速公路", "gāosùgōnglù", "highway"),
    ("博物館", "bówùguǎn", "museum"),
    ("畫", "huà", "painting"),
    ("小說", "xiǎoshuō", "novel"),
    ("詩", "shī", "poem"),
    ("選舉", "xuǎnjǔ", "election"),
    ("總統", "zǒngtǒng", "president"),
    ("士兵", "shìbīng", "soldier"),
    ("武器", "wǔqì", "weapon"),
    ("行星", "xíngxīng", "planet"),
    ("望遠鏡", "wàngyuǎnjìng", "telescope"),
    ("軟體", "ruǎntǐ", "software"),
    ("電子郵件", "diànzǐyóujiàn", "email"),
)

WEDDING: tuple[Row, ...] = (
    ("父母", "fùmǔ", "parents"),
    ("結婚", "jiéhūn", "wedding"),
    ("春天", "chūntiān", "spring"),
    ("台北", "Táiběi", "Taipei"),
    ("家庭", "jiātíng", "family"),
)

RESTAURANT = "ordering food at a restaurant"
WEDDING_PROMPT = "I need words for talking to my parents about a wedding next spring in Taipei"


def _live(reason: str):
    missing = not settings.OPENROUTER_API_KEY.strip()
    return pytest.mark.skipif(missing, reason=reason)


live = _live("Set OPENROUTER_API_KEY, then: uv run pytest -m deck_eval")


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
    belonging: set[int], outsiders: set[int], selected: list[int]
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


def _candidate(card: Card) -> Word:
    return Word(
        id=card.id,
        chinese=card.chinese,
        pinyin=card.pinyin,
        english_basic=card.english,
        hsk_level=card.hsk_level,
    )


@dataclass
class Scenario:
    label: str
    belonging: float
    outsiders: float
    belonging_kept: int
    belonging_total: int
    outsiders_left_out: int
    outsiders_total: int
    selected: int
    latency_s: float | None
    name: str
    cost: float | None = None
    passed: bool | None = None
    failure: str = ""


RESULTS: list[Scenario] = []


class _DeckEvalReporter:
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        outcome = yield
        report = outcome.get_result()
        if report.when != "call" or item.get_closest_marker("deck_eval") is None:
            return
        pending = next((row for row in reversed(RESULTS) if row.passed is None), None)
        if pending is None:
            return
        pending.passed = report.passed
        if report.failed and call.excinfo is not None:
            pending.failure = str(call.excinfo.value).splitlines()[0]

    @pytest.hookimpl(trylast=True)
    def pytest_unconfigure(self, config):
        reporter = config.pluginmanager.get_plugin("terminalreporter")
        if reporter is None or not RESULTS:
            return
        failed = sum(row.passed is not True for row in RESULTS)
        passed = sum(row.passed is True for row in RESULTS)
        reporter.write_sep("=", "deck eval results", bold=True)
        reporter.write_line(_deck_chat_model())
        reporter.write_line(
            f"{failed} failed, {passed} passed",
            red=failed > 0,
            green=failed == 0,
        )
        for row in RESULTS:
            mark = "PASS" if row.passed else "FAIL"
            kept = f"{row.belonging_kept}/{row.belonging_total}"
            left_out = f"{row.outsiders_left_out}/{row.outsiders_total}"
            timing = "      " if row.latency_s is None else f"{row.latency_s:5.3f}s"
            reporter.write_line(
                f"{mark}  {row.label:<16} "
                f"belonging {row.belonging:.3f} kept {kept:>5}  "
                f"outsiders {row.outsiders:.3f} left out {left_out:>5}  "
                f"selected {row.selected:>2}  {timing}  {row.name}",
                green=row.passed is True,
                red=row.passed is not True,
            )
            if row.failure:
                reporter.write_line(f"      {row.failure}", red=True)
        if total := _total_line(RESULTS):
            reporter.write_line(total)


@pytest.fixture(scope="module", autouse=True)
def _report_deck_evals(request):
    manager = request.config.pluginmanager
    if not manager.has_plugin("deck-eval-report"):
        manager.register(_DeckEvalReporter(), "deck-eval-report")
    yield


def _total_line(rows: list[Scenario]) -> str | None:
    """Sum the latency and cost a finished pick returned."""
    measured = [row for row in rows if row.latency_s is not None]
    if not measured:
        return None
    latency = sum(row.latency_s for row in measured if row.latency_s is not None)
    known = [row.cost for row in measured if row.cost is not None]
    absent = sum(row.cost is None for row in measured)
    if not known:
        cost = "absent"
    elif absent:
        cost = f"${sum(known):.6f} ({absent} absent)"
    else:
        cost = f"${sum(known):.6f}"
    return f"total  {latency:.3f}s  cost {cost}"


def _record_pick(
    label: str,
    belonging: list[Card],
    outsiders: list[Card],
    *,
    selected: list[int],
    name: str,
    seconds: float | None,
    cost: float | None,
    failure: str = "",
) -> tuple[float, float]:
    belonging_ids = {card.id for card in belonging}
    outsider_ids = {card.id for card in outsiders}
    chosen = set(selected)
    if failure:
        belonging_score = 0.0
        outsider_score = 0.0
        belonging_kept = 0
        outsiders_left_out = 0
    else:
        belonging_score, outsider_score = score_pick(belonging_ids, outsider_ids, selected)
        belonging_kept = len(chosen & belonging_ids)
        outsiders_left_out = len(outsider_ids - chosen)
    RESULTS.append(
        Scenario(
            label=label,
            belonging=belonging_score,
            outsiders=outsider_score,
            belonging_kept=belonging_kept,
            belonging_total=len(belonging),
            outsiders_left_out=outsiders_left_out,
            outsiders_total=len(outsiders),
            selected=len(selected),
            latency_s=seconds,
            name=name,
            cost=cost,
            passed=False if failure else None,
            failure=failure,
        )
    )
    return belonging_score, outsider_score


def run_case(
    label: str,
    prompt: str,
    size: int,
    belonging: list[Card],
    outsiders: list[Card],
) -> tuple[list[int], str, float, float]:
    deck = [*belonging, *outsiders]
    # Random shuffle for now. May implement a biased shuffle later to better mimic semantic search.
    random.shuffle(deck)
    for card_id, card in enumerate(deck, start=1):
        card.id = card_id

    words = [_candidate(card) for card in deck]
    try:
        returned, name, seconds, cost = _select_ids(prompt, size, words)
    except DeckUnavailable as exc:
        _record_unavailable(label, belonging, outsiders, exc)
        raise AssertionError(_unavailable_message(label, exc)) from exc
    try:
        selected = _saved_ids(returned, {card.id for card in deck}, size)
    except DeckUnavailable as exc:
        _record_unavailable(label, belonging, outsiders, exc, name=name)
        raise AssertionError(_unavailable_message(label, exc)) from exc
    belonging_score, outsider_score = _record_pick(
        label,
        belonging,
        outsiders,
        selected=selected,
        name=name,
        seconds=seconds,
        cost=cost,
    )
    return selected, name, belonging_score, outsider_score


def test_case_sizes_match_the_requests() -> None:
    belonging = cards(FOOD[:20])
    outsiders = cards(POOR[:10])
    assert len(belonging) + len(outsiders) == 30
    assert len(belonging) == 20
    belonging = cards(FOOD[:30])
    outsiders = cards(POOR[:50])
    assert len(belonging) + len(outsiders) == 80
    assert len(outsiders) > 40


def test_score_rewards_kept_belonging_cards_and_skipped_outsiders() -> None:
    belonging, outsiders = score_pick({1, 2, 3, 4}, {5, 6}, [1, 5])
    assert belonging == 0.25
    assert outsiders == 0.5
    belonging, outsiders = score_pick({1, 2}, {3}, [])
    assert belonging == 0.0
    assert outsiders == 1.0


def _unavailable_message(label: str, exc: DeckUnavailable) -> str:
    if exc.seconds is None:
        return f"deck eval case={label} failed: deck unavailable"
    return f"deck eval case={label} failed after {exc.seconds:.3f}s"


def _record_unavailable(
    label: str,
    belonging: list[Card],
    outsiders: list[Card],
    exc: DeckUnavailable,
    *,
    name: str = "",
) -> None:
    if exc.seconds is None:
        _record_pick(
            label,
            belonging,
            outsiders,
            selected=[],
            name=name,
            seconds=None,
            cost=None,
            failure="deck unavailable",
        )
        return
    _record_pick(
        label,
        belonging,
        outsiders,
        selected=[],
        name=name,
        seconds=exc.seconds,
        cost=exc.cost,
        failure=f"deck unavailable after {exc.seconds:.3f}s",
    )


def _row(latency_s: float | None, cost: float | None = None) -> Scenario:
    return Scenario(
        label="size-20",
        belonging=1.0,
        outsiders=1.0,
        belonging_kept=20,
        belonging_total=20,
        outsiders_left_out=10,
        outsiders_total=10,
        selected=20,
        latency_s=latency_s,
        name="Food",
        cost=cost,
    )


def test_a_failed_pick_records_the_timing_the_pick_returned(monkeypatch) -> None:
    def fail(
        _prompt: str, _size: int, _words: list[Word]
    ) -> tuple[list[int], str, float, float | None]:
        raise DeckUnavailable(1.25, None)

    monkeypatch.setattr("api.tests.test_deck_evals._select_ids", fail)
    RESULTS.clear()
    try:
        with pytest.raises(AssertionError, match="size-20"):
            run_case("size-20", RESTAURANT, 20, cards(FOOD[:1]), cards(POOR[:1]))
        row = RESULTS[-1]
        assert row.latency_s == 1.25
        assert row.cost is None
    finally:
        RESULTS.clear()


def test_scoreboard_total_skips_a_parse_or_validation_failure() -> None:
    rows = [_row(1.25, 0.0001), _row(None)]
    assert _total_line(rows) == "total  1.250s  cost $0.000100"
    assert _total_line([_row(None)]) is None


def test_scoreboard_totals_returned_latency_and_cost() -> None:
    rows = [_row(1.25, 0.0001), _row(0.5, 0.0002)]
    assert _total_line(rows) == "total  1.750s  cost $0.000300"


def test_scoreboard_total_marks_a_missing_cost() -> None:
    mixed = [_row(1.0, 0.0001), _row(0.25, None)]
    assert _total_line(mixed) == "total  1.250s  cost $0.000100 (1 absent)"
    missing = [_row(1.2, None), _row(0.3, None)]
    assert _total_line(missing) == "total  1.500s  cost absent"


def test_name_check_accepts_a_short_hint_and_rejects_the_prompt() -> None:
    prompt = RESTAURANT
    assert name_fits("Restaurant food", prompt, ("food", "restaurant"))
    assert not name_fits(prompt, prompt, ("food", "restaurant"))
    assert not name_fits("Airport words", prompt, ("food", "restaurant"))


@live
@pytest.mark.deck_eval
def test_twenty_card_request_fills_from_thirty_and_drops_unrelated() -> None:
    "Base case - 20 cards requested, 20 good candidates"
    belonging = cards(FOOD[:20])
    outsiders = cards(POOR[:10])
    selected, _name, belonging_score, outsider_score = run_case(
        "size-20", RESTAURANT, 20, belonging, outsiders
    )
    assert len(selected) == 20
    assert belonging_score == 1.0, f"belonging {belonging_score:.3f}"
    assert outsider_score == 1.0, f"outsiders {outsider_score:.3f}"


@live
@pytest.mark.deck_eval
def test_forty_card_request_stays_under_size_and_skips_unrelated() -> None:
    "Ask for more cards than there are belonging candidates"
    belonging = cards(FOOD[:20])
    outsiders = cards(POOR[:10])
    selected, _name, belonging_score, outsider_score = run_case(
        "size-40", RESTAURANT, 40, belonging, outsiders
    )
    assert selected
    assert len(selected) < 30
    assert belonging_score == 1.0, f"belonging {belonging_score:.3f}"
    assert outsider_score == 1.0, f"outsiders {outsider_score:.3f}"


@live
@pytest.mark.deck_eval
def test_sixty_card_request_drops_most_poor_matches() -> None:
    belonging = cards(FOOD[:30])
    outsiders = cards(POOR[:50])
    selected, _name, belonging_score, outsider_score = run_case(
        "size-60", RESTAURANT, 60, belonging, outsiders
    )
    assert len(selected) <= 60
    assert belonging_score == 1.0, f"belonging {belonging_score:.3f}"
    assert outsider_score == 1.0, f"outsiders {outsider_score:.3f}"


@live
@pytest.mark.deck_eval
@pytest.mark.parametrize(
    ("label", "prompt", "hints", "belonging", "outsiders"),
    [
        pytest.param(
            "name-wedding",
            WEDDING_PROMPT,
            ("parent", "wedding", "family", "spring", "taipei"),
            cards(WEDDING),
            cards(POOR[:2]),
            id="name-wedding",
        ),
        pytest.param(
            "name-restaurant",
            RESTAURANT,
            ("food", "restaurant", "dining", "meal", "order"),
            cards(FOOD[:6]),
            cards(POOR[:2]),
            id="name-restaurant",
        ),
    ],
)
def test_the_deck_name_condenses_the_prompt(label, prompt, hints, belonging, outsiders) -> None:
    _selected, name, belonging_score, outsider_score = run_case(
        label, prompt, 20, belonging, outsiders
    )
    assert name_fits(name, prompt, hints), name
    assert belonging_score == 1.0, f"belonging {belonging_score:.3f}"
    assert outsider_score == 1.0, f"outsiders {outsider_score:.3f}"
