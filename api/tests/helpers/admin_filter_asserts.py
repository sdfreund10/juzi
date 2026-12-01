from __future__ import annotations


def assert_flagged_queue_contents(body: str, words) -> None:
    assert words["flagged"].chinese in body
    assert words["other_flagged"].chinese in body
    assert words["unflagged"].chinese not in body


def assert_unflagged_filter_contents(body: str, words) -> None:
    assert words["unflagged"].chinese in body
    assert words["flagged"].chinese not in body


def assert_all_list_contents(body: str, words) -> None:
    assert words["flagged"].chinese in body
    assert words["unflagged"].chinese in body


def assert_review_fields(body: str, word, reporter_name: str) -> None:
    assert word.chinese in body
    assert word.pinyin in body
    assert word.english_basic in body
    assert str(word.hsk_level) in body
    assert reporter_name in body


def assert_review_link(body: str, word, change_href: str) -> None:
    assert f'href="{change_href}' in body
    assert f">{word.chinese}</a>" in body
