"""`hip.chores`: TODO.md's Calendar is written from config/calendar.yml, and when each
chore is due."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from hip.chores import Chore, due, load, table, todo_is_current, write_todo


def test_todo_calendar_matches_the_file() -> None:
    assert todo_is_current(load()), "run `hip chores` after editing config/calendar.yml"


def test_every_chore_has_words_and_at_most_one_kind_of_date() -> None:
    for chore in load():
        assert chore.when and chore.chore and chore.steps
        assert not (chore.months and chore.on)


def test_a_recurring_chore_is_due_in_its_months_from_its_first_year() -> None:
    quarterly = Chore("Each quarter", "c", "s", months=(1, 4, 7, 10))
    assert quarterly.due(date(2026, 4, 3)) and not quarterly.due(date(2026, 5, 1))
    later = Chore("Each autumn, from 2027", "c", "s", months=(9,), start=2027)
    assert not later.due(date(2026, 9, 4)) and later.due(date(2027, 9, 3))


def test_a_dated_chore_is_due_five_weeks_ahead_and_stays_due() -> None:
    token = Chore("2027-03-04", "c", "s", on=date(2027, 3, 4))
    assert not token.due(date(2027, 1, 22))
    assert token.due(date(2027, 1, 29))  # the Friday five weeks before
    assert token.due(date(2027, 3, 12))  # overdue: still named


def test_a_month_only_chore_is_due_from_its_month() -> None:
    spring = Chore("Spring 2027", "c", "s", on=date(2027, 4, 1), month_only=True)
    assert not spring.due(date(2027, 3, 26)) and spring.due(date(2027, 4, 2))


def test_a_chore_with_no_date_is_never_due() -> None:
    assert due([Chore("Before it expires", "c", "s")], date(2027, 1, 1)) == []


def test_the_file_refuses_months_and_a_date_together(tmp_path: Path) -> None:
    bad = tmp_path / "calendar.yml"
    bad.write_text(
        '- {when: "x", months: [1], date: "2027-01", chore: "c", steps: "s"}\n'
    )
    with pytest.raises(ValueError, match="not both"):
        load(bad)


def test_writing_replaces_only_the_marked_block(tmp_path: Path) -> None:
    todo = tmp_path / "TODO.md"
    todo.write_text("before\n<!-- chores -->\nold\n<!-- /chores -->\nafter\n")
    chores = [Chore("Each January", "Do it", "here", months=(1,))]
    assert write_todo(chores, todo)
    assert todo.read_text() == (
        "before\n<!-- chores -->\n" + table(chores) + "<!-- /chores -->\nafter\n"
    )
    assert not write_todo(chores, todo)
