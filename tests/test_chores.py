"""`hip.chores`: TODO.md's Calendar is written from config/calendar.yml, and when each
chore is due."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from hip.chores import (
    Chore,
    due,
    load,
    reminder,
    table,
    todo_is_current,
    write_todo,
)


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
        '- {when: "x", months: [1], date: "2027-01", name: "n", chore: "c", steps: "s"}\n'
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


def _chores() -> list[Chore]:
    return [
        Chore("Each December", "c1", "s", name="FCC files", months=(12,)),
        Chore("2027-01-20", "c2", "s", name="Price ends", on=date(2027, 1, 20)),
    ]


def test_the_months_first_reminder_names_everything_due() -> None:
    message, record = reminder(_chores(), date(2026, 12, 3), {})
    assert message is not None
    title, body = message
    assert title == "Chores due in December (1)"
    assert "• FCC files" in body and "Price ends" not in body
    assert record == {"month": "2026-12", "chores": ["c1"]}


def test_later_reminders_name_only_what_became_due() -> None:
    _, record = reminder(_chores(), date(2026, 12, 3), {})
    message, record = reminder(_chores(), date(2026, 12, 10), record)
    assert message is None
    # Five weeks before 2027-01-20 is 2026-12-16.
    message, _ = reminder(_chores(), date(2026, 12, 17), record)
    assert message == ("Newly due chore", "• Price ends\nSteps: docs/TODO.md, Calendar.")


def test_a_new_month_starts_over() -> None:
    sent = {"month": "2026-12", "chores": ["c1", "c2"]}
    message, _ = reminder(_chores(), date(2027, 1, 7), sent)
    assert message is not None and message[0] == "Chores due in January (1)"
    assert "Price ends" in message[1]


def test_every_chore_in_the_file_has_a_short_name() -> None:
    assert all(0 < len(c.name) <= 50 for c in load())
