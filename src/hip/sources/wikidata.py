"""Towns' incorporation dates and the people born in them, from Wikidata (stories).

Wikidata is the structured data behind Wikipedia, every statement CC0. Two questions
asked of its SPARQL service, each answered as one CSV:

* **municipalities** — every New Jersey place with a FIPS 55 code, its county's FIPS
  code and, where recorded, its inception: for a municipality, the date it was
  incorporated or set off. The code and the county make the town's GEOID exactly, no
  name matching. Measured 2026-10-23: 563 of the 564 municipalities matched, 430 with a
  date. A missing date is Wikidata's gap, not a town without a history, and the story
  says how many there are.
* **births** — every person whose place of birth is one of those places, with the
  number of Wikipedia languages that have an article on them: a rough, public measure
  of how widely known someone is. 12,642 people on 2026-10-23. Only people already
  notable enough for Wikidata are in it, and its editors record some towns and some
  eras more fully than others; the story counts notability as Wikidata records it.

The service asks for an identifying User-Agent and stops a query at 60 seconds, so both
step from a town to its county to the state rather than walking every chain of
locations, and an answer cut short is refused (`_fetch_bytes`). `births` reads each
person's English label directly rather than through the label service, which had grown
to 57 seconds by 2026-11-29 and was cut short on 2026-11-27; the direct read takes about
7. Where there is no English label it falls back to the item's id, as the service did,
so the rows are identical (12,352 compared on 2026-11-29).

One pair of layers per scoped state since Milestone 69 (`municipalities`, `births` for
New Jersey; `municipalities_pa`, `births_pa`), each asked of its state's item. Measured
2026-12-13 for Pennsylvania: 3,419 places, matching 2,567 of its 2,571 municipalities
(1,222 with a date) once codes written without the hyphen (`4218672`) are read too;
26,396 births in 41 seconds, inside the service's limit but nearer it than New Jersey's.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path
from typing import ClassVar
from urllib.parse import urlencode

from hip.sources.base import (
    ReleaseRef,
    SourceAdapter,
    SourceError,
    scoped_layer,
)

ENDPOINT = "https://query.wikidata.org/sparql"

# Each state's Wikidata item. Reviewed per state.
STATE_ITEMS = {"NJ": "Q1408", "PA": "Q1400"}

# Each question, with `{state}` standing for the state's item.
QUERIES = {
    "municipalities": """
SELECT ?item ?fips ?county ?inception WHERE {
  ?item wdt:P774 ?fips ; wdt:P131 ?c .
  ?c wdt:P131 wd:{state} ; wdt:P882 ?county .
  OPTIONAL { ?item wdt:P571 ?inception }
}""",
    "births": """
SELECT ?place ?person ?personLabel ?links WHERE {
  ?place wdt:P774 ?fips ; wdt:P131 ?c .
  ?c wdt:P131 wd:{state} .
  ?person wdt:P19 ?place ; wdt:P31 wd:Q5 ; wikibase:sitelinks ?links .
  OPTIONAL { ?person rdfs:label ?en . FILTER(lang(?en) = "en") }
  BIND(COALESCE(?en, STRAFTER(STR(?person), "/entity/")) AS ?personLabel)
}""",
}


class WikidataAdapter(SourceAdapter):
    source_id: ClassVar[str] = "wikidata"
    default_vintage: ClassVar[str] = "current"
    states: ClassVar[tuple[str, ...] | None] = tuple(STATE_ITEMS)
    # Edited continuously; a story about history needs nothing fresher than a month.
    revalidate_after: ClassVar[timedelta] = timedelta(days=30)
    headers: dict[str, str] = {  # noqa: RUF012 - the base class's instance attribute
        "User-Agent": "housing-intelligence/0.2 (public data research; "
        "https://github.com/jasonli-git/housing-intelligence)",
        "Accept": "text/csv",
    }

    def __init__(self, states: Sequence[str] = ("NJ",)) -> None:
        self.scoped = [s.upper() for s in states]
        unknown = [s for s in self.scoped if s not in STATE_ITEMS]
        if unknown:
            raise SourceError(f"Wikidata state items not reviewed for {unknown}")

    def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
        # `replace`, not `format`: the queries are full of braces. New Jersey's URL is
        # the one it had alone, so its cached answers still stand.
        return [
            ReleaseRef(
                source_id=self.source_id,
                layer=scoped_layer(layer, state),
                vintage=vintage or self.default_vintage,
                url=f"{ENDPOINT}?"
                + urlencode(
                    {"query": query.strip().replace("{state}", STATE_ITEMS[state])}
                ),
            )
            for state in self.scoped
            for layer, query in QUERIES.items()
        ]

    csv_encoding: ClassVar[str] = "utf-8"

    @classmethod
    def filename(cls, ref: ReleaseRef) -> str:
        return f"{ref.layer}.csv"

    def _fetch_bytes(self, ref: ReleaseRef, destination: Path) -> None:
        """The answer, refused if the service gave up partway through it.

        A query running into the 60-second limit is not an error status: the service
        has already sent 200 and some rows, and appends the Java exception to the CSV.
        Measured 2026-10-23, when walking every place's whole chain of locations to New
        Jersey did exactly that; the queries now step from town to county to state.

        The whole answer is searched, not its end: on 2026-11-27 the appended trace ran to
        5,230 bytes, past the 4,096-byte tail this once read, and a cut-off `births`
        was kept as a release. The markers are the service's own, so a person's name
        cannot trip them.
        """
        super()._fetch_bytes(ref, destination)
        body = destination.read_bytes()
        markers = (b"SPARQL-QUERY: queryStr=", b"java.util.concurrent.TimeoutException")
        if any(marker in body for marker in markers):
            raise SourceError(f"{ref.source_id}/{ref.layer}: the query timed out")
