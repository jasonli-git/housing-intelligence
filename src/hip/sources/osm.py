"""Shops, cafés and diners from OpenStreetMap (the visual stories).

Geofabrik republishes OpenStreetMap cut to each U.S. state, daily, as one `.osm.pbf`
file: New Jersey's was 164 MB on 2026-10-22. One layer per scoped state since Milestone
69 (`places`, `places_pa`); the source keeps the id `osm_nj` it had alone, since its
releases and every count cite it, and renaming it would re-date them for nothing.

The stories count a few named chains and one kind of restaurant per town — Wawa and
QuickChek, Starbucks and Dunkin', Trader Joe's and Whole Foods, and diners — so landing
keeps only places that have a name and a shop, an amenity or a brand, as points
(`hip.landing.osm`).

**Licence.** OpenStreetMap is © its contributors under the Open Database License. Its
attribution must be shown, and a database derived from it and made public — the
per-town counts this platform publishes are one — must be offered under the ODbL too.
The owner accepted that for these counts on 2026-10-22; the notice every page and
download carries says both (`config/sources.yml`).

Volunteer-mapped: a chain's every branch is usually there, but a diner nobody tagged as
one is not, so counts are a floor, and the pages say so.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from typing import ClassVar

from hip.sources.base import (
    ReleaseRef,
    SourceAdapter,
    SourceError,
    layer_state,
    scoped_layer,
)

GEOFABRIK = "https://download.geofabrik.de/north-america/us"
# Each state's extract, by Geofabrik's name for it. Reviewed per state.
EXTRACTS = {"NJ": "new-jersey", "PA": "pennsylvania"}
# New Jersey's, by the name it had alone.
PBF_URL = f"{GEOFABRIK}/{EXTRACTS['NJ']}-latest.osm.pbf"


class OsmAdapter(SourceAdapter):
    source_id: ClassVar[str] = "osm_nj"
    default_vintage: ClassVar[str] = "current"
    landing_format: ClassVar[str] = "osm"
    states: ClassVar[tuple[str, ...] | None] = tuple(EXTRACTS)
    # Rebuilt daily; the stories need nothing fresher than a month.
    revalidate_after: ClassVar[timedelta] = timedelta(days=30)

    def __init__(self, states: Sequence[str] = ("NJ",)) -> None:
        self.scoped = [s.upper() for s in states]
        unknown = [s for s in self.scoped if s not in EXTRACTS]
        if unknown:
            raise SourceError(f"OpenStreetMap extracts not reviewed for {unknown}")

    def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
        return [
            ReleaseRef(
                source_id=self.source_id,
                layer=scoped_layer("places", state),
                vintage=vintage or self.default_vintage,
                url=f"{GEOFABRIK}/{EXTRACTS[state]}-latest.osm.pbf",
            )
            for state in self.scoped
        ]

    @classmethod
    def filename(cls, ref: ReleaseRef) -> str:
        return f"{EXTRACTS[layer_state(ref.layer, 'places')]}-latest.osm.pbf"
