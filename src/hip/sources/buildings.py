"""Every building's outline in each scoped state, from Microsoft's footprints (stories).

Microsoft traced building outlines from aerial imagery with a neural network and
published them by state: New Jersey's 2,550,308 as one zipped GeoJSON of 682 MiB.
Landing keeps each building's centre and its area in square feet, not the outline
(`hip.landing.footprints`), and the story reads the size of the buildings standing on
homes' land. An outline is the roof seen from above, so a porch or a garage joined to
the house is part of it, and two attached houses may be one shape. One file and one
layer per state since Milestone 69 (`buildings`, `buildings_pa`; Pennsylvania's 177 MB
zipped on 2026-12-13).

Licence: ODbL 1.0, as OpenStreetMap is (`hip.sources.osm`), so the per-town figures
derived from it carry the same notice and are offered under the same licence.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar

from hip.sources.base import (
    ReleaseRef,
    SourceAdapter,
    SourceError,
    layer_state,
    scoped_layer,
)

BASE = "https://minedbuildings.z5.web.core.windows.net/legacy/usbuildings-v2"
# Each state's file, by Microsoft's name for it, and the projection its areas are
# measured on with the factor to square feet. New Jersey's State Plane is in feet;
# Pennsylvania spans two State Plane zones, so its areas are measured on the equal-area
# CONUS Albers (EPSG:5070, metres). Either is exact to well under 1% at a house's size.
FILES = {"NJ": "NewJersey", "PA": "Pennsylvania"}
AREA_CRS = {"NJ": ("EPSG:3424", 1.0), "PA": ("EPSG:5070", 10.763910416709722)}
# New Jersey's, by the name it had alone.
URL = f"{BASE}/{FILES['NJ']}.geojson.zip"


def area_crs(layer: str) -> tuple[str, float]:
    """The projection and square-foot factor for a `buildings` layer's state."""
    return AREA_CRS[layer_state(layer, "buildings")]


class FootprintsAdapter(SourceAdapter):
    source_id: ClassVar[str] = "msft_buildings"
    # The 2018 release, revised in place once (v2); a story needs no newer one.
    default_vintage: ClassVar[str] = "v2"
    landing_format: ClassVar[str] = "footprints"
    states: ClassVar[tuple[str, ...] | None] = tuple(FILES)

    def __init__(self, states: Sequence[str] = ("NJ",)) -> None:
        self.scoped = [s.upper() for s in states]
        unknown = [s for s in self.scoped if s not in FILES]
        if unknown:
            raise SourceError(f"Footprint files not reviewed for {unknown}")

    def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
        return [
            ReleaseRef(
                source_id=self.source_id,
                layer=scoped_layer("buildings", state),
                vintage=vintage or self.default_vintage,
                url=f"{BASE}/{FILES[state]}.geojson.zip",
            )
            for state in self.scoped
        ]

    @classmethod
    def filename(cls, ref: ReleaseRef) -> str:
        return f"{FILES[layer_state(ref.layer, 'buildings')]}.geojson.zip"
