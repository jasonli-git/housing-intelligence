"""The project's dated and recurring chores, from `config/calendar.yml`.

TODO.md's Calendar table is written from that file between `<!-- chores -->` and
`<!-- /chores -->`, as STORIES.md is from the story register: `hip chores` rewrites it,
and `hip chores --check` and `tests/test_chores.py` fail when the two differ. Keeping
each chore's due months as data, beside the words the table shows, lets
`hip chores --due` list what is due in a month rather than leaving it to be remembered.

A chore is due:

- recurring (`months`, from the year `from` if given): in each of its months;
- one-off with a day (`date: YYYY-MM-DD`): from five weeks before the day, so a
  token that expires on the 4th is named on the Fridays before it does;
- one-off with a month (`date: YYYY-MM`): from that month.

A one-off stays due until its row is removed: an overdue chore is named, not dropped. A
chore with neither field has no known date and is never named.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CALENDAR = ROOT / "config" / "calendar.yml"
TODO = ROOT / "docs" / "TODO.md"
BLOCK = re.compile(r"(<!-- chores -->\n)(?P<table>.*?)(<!-- /chores -->)", re.S)
LEAD = timedelta(weeks=5)
# What the Thursday reminder last named; under logs/, which git ignores.
SENT = ROOT / "logs" / "chores-reminded.json"


@dataclass(frozen=True)
class Chore:
    when: str
    chore: str
    steps: str
    name: str = ""
    months: tuple[int, ...] = ()
    start: int | None = None
    on: date | None = None
    month_only: bool = False

    def due(self, today: date) -> bool:
        if self.months:
            return today.month in self.months and today.year >= (self.start or 0)
        if self.on is None:
            return False
        if self.month_only:
            return (today.year, today.month) >= (self.on.year, self.on.month)
        return today >= self.on - LEAD


def _when(raw: object) -> tuple[date | None, bool]:
    if raw is None:
        return None, False
    text = str(raw)
    if re.fullmatch(r"\d{4}-\d{2}", text):
        year, month = map(int, text.split("-"))
        return date(year, month, 1), True
    return date.fromisoformat(text), False


def load(path: Path = CALENDAR) -> list[Chore]:
    entries = yaml.safe_load(path.read_text()) or []
    chores = []
    for n, entry in enumerate(entries, 1):
        unknown = set(entry) - {
            "when",
            "name",
            "months",
            "from",
            "date",
            "chore",
            "steps",
        }
        if unknown:
            raise ValueError(f"{path.name} entry {n}: unknown fields {sorted(unknown)}")
        if not entry.get("name"):
            raise ValueError(f"{path.name} entry {n}: every chore needs a short name")
        months = tuple(entry.get("months") or ())
        if months and "date" in entry:
            raise ValueError(f"{path.name} entry {n}: give months or a date, not both")
        if any(not 1 <= m <= 12 for m in months):
            raise ValueError(f"{path.name} entry {n}: months run 1 to 12")
        on, month_only = _when(entry.get("date"))
        chores.append(
            Chore(
                when=str(entry["when"]),
                chore=str(entry["chore"]),
                steps=str(entry["steps"]),
                name=str(entry["name"]),
                months=months,
                start=entry.get("from"),
                on=on,
                month_only=month_only,
            )
        )
    return chores


def table(chores: list[Chore]) -> str:
    rows = ["| When | Chore | Steps |", "|---|---|---|"]
    rows += [f"| {c.when} | {c.chore} | {c.steps} |" for c in chores]
    return "\n".join(rows) + "\n"


def write_todo(chores: list[Chore], todo: Path = TODO) -> bool:
    """Rewrite TODO.md's Calendar table; whether anything changed."""
    text = todo.read_text()
    if not BLOCK.search(text):
        raise ValueError(f"{todo.name} has no <!-- chores --> block")
    updated = BLOCK.sub(lambda m: m[1] + table(chores) + m[3], text)
    if updated != text:
        todo.write_text(updated)
    return updated != text


def todo_is_current(chores: list[Chore], todo: Path = TODO) -> bool:
    match = BLOCK.search(todo.read_text())
    return match is not None and match["table"] == table(chores)


def due(chores: list[Chore], today: date) -> list[Chore]:
    return [c for c in chores if c.due(today)]


def reminder(
    chores: list[Chore], today: date, sent: dict[str, object]
) -> tuple[tuple[str, str] | None, dict[str, object]]:
    """The Thursday evening notification, and what to remember having sent.

    `sent` is the record of the last run: the month and the chores already named in
    it. A new month starts empty, so its first run names everything due that month;
    later runs name only chores that became due since (a dated one entering its five
    weeks). Returns (title, message), or None when there is nothing new.
    """
    month = f"{today:%Y-%m}"
    named = sent.get("chores")
    already: set[str] = set()
    if sent.get("month") == month and isinstance(named, list):
        already = {str(c) for c in named}
    found = due(chores, today)
    fresh = [c for c in found if c.chore not in already]
    record: dict[str, object] = {
        "month": month,
        "chores": sorted(already | {c.chore for c in found}),
    }
    if not fresh:
        return None, record
    lines = "\n".join(f"• {c.name}" for c in fresh)
    if already:
        title = "Newly due chore" if len(fresh) == 1 else "Newly due chores"
    else:
        title = f"Chores due in {today:%B} ({len(fresh)})"
    return (title, f"{lines}\nSteps: docs/TODO.md, Calendar."), record
