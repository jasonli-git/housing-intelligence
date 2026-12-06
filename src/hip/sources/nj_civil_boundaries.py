"""When each New Jersey municipality took its present form, from John P. Snyder's The
Story of New Jersey's Civil Boundaries, 1606-1968 (NJ Geological Survey Bulletin 67).

Boroughitis read Wikidata's inception, which for many towns is a settlement date:
Runnemede 1625 where Snyder has its borough formed in 1926, Chatham 1709 for 1897
(review of 2026-11-06). Wikidata records almost no incorporation date apart from it
(1 of 997 New Jersey places carried a start time on its type, 2026-11-06), so this book,
the reference the state's own boundary records and most secondary lists cite, is the
source; Wikidata stays the fallback for a town the book does not name.

The book's chapter III lists every municipality county by county, each heading
("Oaklyn borough", an asterisk for one since gone) followed by dated events, the first of
which made it: "1905 Mar. 13 Formed from Haddon twp." The New Jersey State Library's
scan is read with `pdftotext`, so the text carries the scan's OCR slips ("Avalon
borougb", "19{t3"): a heading is matched loosely, and a year that is not four digits
leaves the town to the fallback rather than guessing.

A town's year is when it became the kind of municipality it is now. "Replaced Riverside
bor." on River Edge borough is a rename, so the year is Riverside's (1894); "Replaced
Eatontown twp." on Eatontown borough is a change of form, so the year is 1926, when the
borough began. The book stops in 1968, so the names given since (Toms River was Dover
township until 1992) are mapped to the names it uses (`RENAMED_SINCE`).
"""

from __future__ import annotations

import re
from datetime import timedelta
from typing import ClassVar

from hip.sources.base import ReleaseRef, SourceAdapter

# The NJ State Library's scan of the 1969 edition (handle 10929/21587).
PDF_URL = (
    "https://dspace.njstatelib.org/server/api/core/bitstreams/"
    "2c5a6247-e7ee-4ca5-9e9d-7bafa56c4a4d/content"
)

COUNTY_FIPS = {
    "Atlantic": "001",
    "Bergen": "003",
    "Burlington": "005",
    "Camden": "007",
    "Cape May": "009",
    "Cumberland": "011",
    "Essex": "013",
    "Gloucester": "015",
    "Hudson": "017",
    "Hunterdon": "019",
    "Mercer": "021",
    "Middlesex": "023",
    "Monmouth": "025",
    "Morris": "027",
    "Ocean": "029",
    "Passaic": "031",
    "Salem": "033",
    "Somerset": "035",
    "Sussex": "037",
    "Union": "039",
    "Warren": "041",
}

# Today's name -> the name the 1969 book lists, for towns renamed since. Each is a rename
# of the same municipality, so its year carries over.
RENAMED_SINCE: dict[tuple[str, str], str] = {
    ("Bergen", "Elmwood Park borough"): "East Paterson borough",
    ("Passaic", "Woodland Park borough"): "West Paterson borough",
    ("Monmouth", "Lake Como borough"): "South Belmar borough",
    ("Monmouth", "Tinton Falls borough"): "New Shrewsbury borough",
    ("Monmouth", "Aberdeen township"): "Matawan township",
    ("Ocean", "Toms River township"): "Dover township",
    ("Ocean", "Barnegat township"): "Union township",
    ("Morris", "Long Hill township"): "Passaic township",
    ("Middlesex", "Old Bridge township"): "Madison township",
    ("Mercer", "Robbinsville township"): "Washington township",
    # Not renamed, but spelled with a hyphen in the book.
    ("Somerset", "Peapack and Gladstone borough"): "Peapack-Gladstone borough",
    ("Salem", "Carneys Point township"): "Upper Penns Neck township",
}

# Entries the scan's OCR garbled past matching ("Winslow town.thip", "Watcbung", a year
# read as "i885"), each read by hand from the same pages of the book on 2026-12-06. The
# year follows the parser's rule: the first dated event, or the earlier town's year where
# the entry replaces one of the same type (Lopatcong replaced Phillipsburg township).
READ_BY_HAND: dict[tuple[str, str], tuple[int, str]] = {
    ("Burlington", "Bordentown township"): (
        1852,
        "1852 Mar. 8 Formed from Chesterfield and Mansfield twps.",
    ),
    ("Burlington", "Edgewater Park township"): (
        1924,
        "1924 Feb. 26 Formed from Beverly twp.",
    ),
    ("Camden", "Merchantville borough"): (
        1874,
        "1874 Mar. 3 Formed from Stockton and Delaware twps.",
    ),
    ("Camden", "Winslow township"): (1845, "1845 Mar. 8 Formed from Gloucester twp."),
    ("Cumberland", "Lawrence township"): (
        1885,
        "1885 Feb. 17 Formed from Fairfield twp.",
    ),
    ("Gloucester", "West Deptford township"): (
        1871,
        "1871 Mar. 1 Formed from Deptford twp.",
    ),
    ("Hunterdon", "Bloomsbury borough"): (
        1905,
        "1905 Mar. 30 Formed from Bethlehem twp.",
    ),
    ("Mercer", "West Windsor township"): (
        1797,
        "1797 Feb. 9 Formed from Windsor twp. in Middlesex Co.",
    ),
    ("Somerset", "South Bound Brook borough"): (
        1907,
        "1907 Apr. 11 Replaced South Bound Brook town.",
    ),
    ("Somerset", "Watchung borough"): (
        1926,
        "1926 Mar. 23 Formed from North Plainfield twp.",
    ),
    ("Sussex", "Franklin borough"): (1913, "1913 Mar. 18 Formed from Hardyston twp."),
    ("Union", "Winfield township"): (
        1941,
        "1941 Aug. 6 Formed from Linden city and Clark twp.",
    ),
    ("Warren", "Allamuchy township"): (1873, "1873 Apr. 4 Formed from Independence twp."),
    ("Warren", "Frelinghuysen township"): (1848, "1848 Mar. 7 Formed from Hardwick twp."),
    ("Warren", "Lopatcong township"): (
        1851,
        "1863 Mar. 18 Replaced Phillipsburg twp. (formed 1851 Mar. 7)",
    ),
}

# Towns that took their present form after the book's 1968 end, so it cannot date them.
# Essex County's three became townships in 1981, when federal revenue sharing began
# paying townships directly; Princeton is the borough and township consolidated in 2013.
SINCE_THE_BOOK: dict[tuple[str, str], tuple[int, str]] = {
    ("Essex", "Belleville township"): (
        1981,
        "1981 Became a township (was a town from 1910)",
    ),
    ("Essex", "Verona township"): (
        1981,
        "1981 Became a township (was a borough from 1907)",
    ),
    ("Essex", "West Caldwell township"): (
        1981,
        "1981 Became a township (was a borough from 1904)",
    ),
    ("Mercer", "Princeton"): (
        2013,
        "2013 Jan. 1 Princeton borough and Princeton township consolidated",
    ),
}

TYPES = {
    "borough": "borough",
    "township": "township",
    "city": "city",
    "town": "town",
    "village": "village",
}
# OCR slips seen in the scan's headings.
TYPE_SLIPS = {
    "borougb": "borough",
    "boroug": "borough",
    "borongh": "borough",
    "towuship": "township",
    "townsbip": "township",
}
ABBREVIATED = {
    "bor": "borough",
    "twp": "township",
    "city": "city",
    "town": "town",
    "village": "village",
    "vil": "village",
}

_HEAD = re.compile(
    r"^([A-Z][A-Za-z.' -]+?) (" + "|".join([*TYPES, *TYPE_SLIPS]) + r")\b"
    r"(?P<tail>[^A-Za-z]{0,8})$"
)
_COUNTY = re.compile(r"^([A-Z][A-Z ]+?) COUNTY$")
_EVENT = re.compile(r"^(?P<year>\d{4})\b")
_RENAMED = re.compile(r"Replaced (.+?) (bor|twp|city|town|village|vil)\b")


def _norm(name: str) -> str:
    return re.sub(r"[^a-z]", "", name.lower())


def parse_entries(text: str) -> list[dict[str, object]]:
    """Every municipality heading in chapter III with its first dated event."""
    entries: list[dict[str, object]] = []
    county: str | None = None
    current: dict[str, object] | None = None
    started = False
    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if not started:
            started = line == "ATLANTIC COUNTY"
            if started:
                county = "Atlantic"
            continue
        if "MISCELLANEOUS TABLES" in line:
            break
        county_heading = _COUNTY.match(line)
        if county_heading and county_heading.group(1).title() in COUNTY_FIPS:
            county = county_heading.group(1).title()
            continue
        head = _HEAD.match(line)
        if head and county:
            word = head.group(2)
            current = {
                "county": county,
                "name": head.group(1).strip(),
                "type": TYPES.get(word) or TYPE_SLIPS[word],
                "defunct": "*" in head.group("tail"),
                "year": None,
                "event": None,
            }
            entries.append(current)
            continue
        if current is not None and current["event"] is None:
            event = _EVENT.match(line)
            if event:
                year = int(event.group("year"))
                current["year"] = year if 1600 <= year <= 1968 else None
                current["event"] = line[:120]
    return entries


def resolve(entries: list[dict[str, object]]) -> list[dict[str, object]]:
    """Each entry's year as a municipality of its type, following renames back."""
    index: dict[tuple[object, str, object], dict[str, object]] = {}
    for e in entries:
        index.setdefault((e["county"], _norm(str(e["name"])), e["type"]), e)

    def year_of(e: dict[str, object], depth: int = 0) -> object:
        renamed = _RENAMED.search(str(e["event"] or ""))
        if renamed and ABBREVIATED[renamed.group(2)] == e["type"] and depth < 5:
            before = index.get((e["county"], _norm(renamed.group(1)), e["type"]))
            if before is not None:
                return year_of(before, depth + 1)
        return e["year"]

    rows = []
    for e in entries:
        rows.append(
            {
                "county_fips": "34" + COUNTY_FIPS[str(e["county"])],
                "county": e["county"],
                "name": f"{e['name']} {e['type']}",
                "defunct": e["defunct"],
                "year": year_of(e),
                "event": e["event"],
            }
        )
    # Today's names for towns renamed since 1968, each a copy of its 1969 entry.
    by_name = {(r["county"], _norm(str(r["name"]))): r for r in rows if not r["defunct"]}
    for (county, today), then in RENAMED_SINCE.items():
        found = by_name.get((county, _norm(then)))
        if found is not None:
            event = f"(as {then}) {found['event']}"
            rows.append({**found, "name": today, "event": event})
    # Hand-read entries fill only what the OCR missed or could not date; a later,
    # cleaner scan wins wherever it reads a year.
    current = {(r["county"], _norm(str(r["name"]))): r for r in rows if not r["defunct"]}
    for added in (READ_BY_HAND, SINCE_THE_BOOK):
        for (county, name), (year, event) in added.items():
            found = current.get((county, _norm(name)))
            if found is None:
                rows.append(
                    {
                        "county_fips": "34" + COUNTY_FIPS[county],
                        "county": county,
                        "name": name,
                        "defunct": False,
                        "year": year,
                        "event": event,
                    }
                )
            elif found["year"] is None:
                found.update(year=year, event=event)
    return rows


class NjCivilBoundariesAdapter(SourceAdapter):
    source_id: ClassVar[str] = "nj_civil_boundaries"
    default_vintage: ClassVar[str] = "1969"
    landing_format: ClassVar[str] = "pdf"
    states: ClassVar[tuple[str, ...] | None] = ("NJ",)
    # A book: the scan does not change, so a year between checks is plenty.
    revalidate_after: ClassVar[timedelta] = timedelta(days=365)
    headers: dict[str, str] = {  # noqa: RUF012 - the base class's instance attribute
        "User-Agent": "housing-intelligence/0.2 (public data research; "
        "https://github.com/jasonli-git/housing-intelligence)",
    }

    def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
        return [
            ReleaseRef(
                source_id=self.source_id,
                layer="municipalities",
                vintage=vintage or self.default_vintage,
                url=PDF_URL,
            )
        ]

    @classmethod
    def filename(cls, ref: ReleaseRef) -> str:
        return "bulletin67.pdf"

    @classmethod
    def pdf_records(cls, text: str, ref: ReleaseRef) -> list[dict[str, object]]:
        return resolve(parse_entries(text))
