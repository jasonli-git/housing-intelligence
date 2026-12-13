"""The story sources opened to Pennsylvania (Milestone 69).

Each adapter reads one layer per scoped state: New Jersey's keeps the name, URL and file
it had alone, so its cached releases still answer; Pennsylvania's carries its code. A
state no one has reviewed is refused rather than read to a guess.
"""

from __future__ import annotations

import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from hip.landing.footprints import land_footprints
from hip.sources import nclimgrid
from hip.sources.base import Release, SourceError
from hip.sources.buildings import FootprintsAdapter
from hip.sources.imagery import GRIDS, ElevationAdapter, TreeCanopyAdapter
from hip.sources.manual_rasters import NightLightsAdapter, NoiseAdapter
from hip.sources.nclimgrid import NClimGridAdapter
from hip.sources.nlcd import ImperviousAdapter
from hip.sources.osm import OsmAdapter
from hip.sources.overture import OvertureAdapter
from hip.sources.tiger import TigerRoadsAdapter
from hip.sources.wikidata import WikidataAdapter

BOTH = ("NJ", "PA")


@pytest.mark.parametrize(
    ("adapter", "nj", "pa"),
    [
        (TreeCanopyAdapter, "canopy", "canopy_pa"),
        (ElevationAdapter, "elevation", "elevation_pa"),
        (NoiseAdapter, "noise", "noise_pa"),
        (NightLightsAdapter, "lights", "lights_pa"),
        (ImperviousAdapter, "impervious", "impervious_pa"),
        (OvertureAdapter, "places", "places_pa"),
        (OsmAdapter, "places", "places_pa"),
        (FootprintsAdapter, "buildings", "buildings_pa"),
    ],
)
def test_each_state_is_its_own_layer(adapter: type, nj: str, pa: str) -> None:
    alone = adapter().refs()
    both = adapter(states=BOTH).refs()
    assert [r.layer for r in both] == [nj, pa]
    # New Jersey's release is the one it had before a second state.
    assert both[0] == alone[0]


@pytest.mark.parametrize(
    "adapter",
    [
        TreeCanopyAdapter,
        NoiseAdapter,
        ImperviousAdapter,
        OvertureAdapter,
        OsmAdapter,
        FootprintsAdapter,
        TigerRoadsAdapter,
        WikidataAdapter,
    ],
)
def test_an_unreviewed_state_is_refused(adapter: type) -> None:
    with pytest.raises(SourceError):
        adapter(states=["NY"])


def test_pennsylvania_s_image_is_its_own_box_inside_the_service_limit() -> None:
    nj, pa = GRIDS["NJ"], GRIDS["PA"]
    assert (nj.box, nj.width, nj.height) == ((-75.6, 38.9, -73.88, 41.36), 1720, 2460)
    for grid in (nj, pa):
        xmin, ymin, xmax, ymax = grid.box
        # About 0.001 degrees a pixel each way, as New Jersey's.
        assert abs((xmax - xmin) / grid.width - 0.001) < 1e-6
        assert abs((ymax - ymin) / grid.height - 0.001) < 1e-6
    # The elevation service answers images up to 8,000 pixels a side (2026-12-13).
    assert max(pa.width, pa.height) <= 8000
    # Pennsylvania's extent: Ohio line to the Delaware, Maryland to Lake Erie.
    xmin, ymin, xmax, ymax = pa.box
    assert xmin < -80.52 and xmax > -74.69 and ymin < 39.72 and ymax > 42.27
    url = TreeCanopyAdapter(states=BOTH).refs()[1].url
    assert "bbox=-80.64,39.62,-74.57,42.37" in url and "size=6070,2750" in url


def test_pennsylvania_s_roads_are_its_67_counties() -> None:
    refs = TigerRoadsAdapter(states=BOTH).refs()
    pa = [r for r in refs if r.layer.endswith("_pa")]
    assert len(refs) == 21 + 67
    assert pa[0].layer == "roads_001_pa"
    assert pa[0].url.endswith("tl_2025_42001_roads.zip")
    assert pa[-1].url.endswith("tl_2025_42133_roads.zip")
    assert len({r.layer for r in refs}) == len(refs)


def test_pennsylvania_s_extract_and_footprints_are_its_own_files() -> None:
    osm = OsmAdapter(states=BOTH).refs()[1]
    assert osm.url.endswith("/pennsylvania-latest.osm.pbf")
    assert OsmAdapter.filename(osm) == "pennsylvania-latest.osm.pbf"
    buildings = FootprintsAdapter(states=BOTH).refs()[1]
    assert buildings.url.endswith("/Pennsylvania.geojson.zip")
    assert FootprintsAdapter.filename(buildings) == "Pennsylvania.geojson.zip"


def test_wikidata_asks_pennsylvania_s_item() -> None:
    refs = WikidataAdapter(states=BOTH).refs()
    assert [r.layer for r in refs] == [
        "municipalities",
        "births",
        "municipalities_pa",
        "births_pa",
    ]
    for ref, item in zip(refs, ("Q1408", "Q1408", "Q1400", "Q1400"), strict=True):
        query = parse_qs(urlparse(ref.url).query)["query"][0]
        assert f"wd:{item}" in query and "{state}" not in query


def test_nclimgrid_keeps_each_state_s_rows_in_its_own_layer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            text="region_type,fips,date,tmax\n"
            "cty,34001,2020-07-01,    33.10\n"
            "cty,42001,2020-07-01,    31.00\n"
            "cty,42003,2020-07-01,    32.50\n",
        )

    real = httpx.Client
    monkeypatch.setattr(
        nclimgrid.httpx,
        "Client",
        lambda **kw: real(transport=httpx.MockTransport(answer), **kw),
    )
    adapter = NClimGridAdapter(states=BOTH)
    ref = next(r for r in adapter.refs() if r.layer == "tmax_pa" and r.vintage == "2020")
    assert NClimGridAdapter.filename(ref) == "pa-summer-2020.csv"
    out = tmp_path / "pa.csv"
    adapter._fetch_bytes(ref, out)
    rows = out.read_text().splitlines()[1:]
    assert {line.split(",")[1] for line in rows} == {"42001", "42003"}
    nj = next(r for r in adapter.refs() if r.layer == "tmax" and r.vintage == "2020")
    assert NClimGridAdapter.filename(nj) == "nj-summer-2020.csv"


def test_a_downloaded_raster_is_cut_to_pennsylvania_s_grid(tmp_path: Path) -> None:
    import numpy as np
    import rasterio
    from rasterio.transform import from_bounds

    # Night lights are one global file; Pennsylvania's cut is its own grid.
    tif = tmp_path / "VNL_npp_2024_global_average_masked.tif"
    data = np.full((60, 120), 2.0, dtype="float32")
    with rasterio.open(
        tif, "w", driver="GTiff", width=120, height=60, count=1, dtype="float32",
        crs="EPSG:4326", transform=from_bounds(-82, 38, -72, 43, 120, 60),
    ) as out:  # fmt: skip
        out.write(data, 1)
    adapter = NightLightsAdapter(states=BOTH)
    header, pixels = adapter.cut(adapter._open_path(tif, "PA"), GRIDS["PA"])
    values = np.frombuffer(pixels, dtype="<f4")
    assert (header["width"], header["height"]) == (6070, 2750)
    assert (header["xmin"], header["ymax"]) == (-80.64, 42.37)
    assert values.size == 6070 * 2750 and float(values.max()) == 2.0


def test_pennsylvania_s_footprints_are_measured_in_square_feet(tmp_path: Path) -> None:
    # A 20 m by 20 m square near Harrisburg: about 4,306 square feet, measured on CONUS
    # Albers since Pennsylvania spans two State Plane zones.
    lon, lat = -76.88, 40.27
    d_lon, d_lat = 20 / 85_000, 20 / 111_000
    square = [
        [lon, lat],
        [lon + d_lon, lat],
        [lon + d_lon, lat + d_lat],
        [lon, lat + d_lat],
        [lon, lat],
    ]
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {"type": "Polygon", "coordinates": [square]},
            }
        ],
    }
    raw = tmp_path / "raw" / "msft_buildings" / "abc"
    raw.mkdir(parents=True)
    path = raw / "Pennsylvania.geojson.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Pennsylvania.geojson", json.dumps(geojson))
    release = Release(
        ref=FootprintsAdapter(states=BOTH).refs()[1], path=path, sha256="f" * 64,
        size_bytes=1, fetched_at=datetime.now(UTC),
    )  # fmt: skip
    table = land_footprints(release, parquet_dir=tmp_path / "parquet")

    import duckdb

    sqft = duckdb.sql(f"SELECT sqft FROM '{table.path}'").fetchone()[0]
    assert table.path.name == "buildings_pa.parquet"
    assert 3_900 < sqft < 4_700


def test_a_big_image_is_asked_for_in_tiles_and_stitched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 3DEP answered Pennsylvania's whole image with a 504 (2026-12-13), so an image
    # bigger than New Jersey's is asked for in tiles. Each fake tile's pixel holds its
    # own column and row in the whole image, so a tile laid out of place shows.
    import numpy as np
    from rasterio.io import MemoryFile
    from rasterio.transform import from_bounds

    from hip.sources import imagery

    grid = imagery.Grid((-80.0, 40.0, -79.7, 40.1), 300, 100)
    monkeypatch.setitem(imagery.GRIDS, "PA", grid)
    monkeypatch.setattr(imagery, "TILE_PIXELS", 8_000)
    asked: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        west, south, east, north = map(float, request.url.params["bbox"].split(","))
        width, height = map(int, request.url.params["size"].split(","))
        asked.append(request.url.params["size"])
        col0, row0 = round((west + 80.0) / 0.001), round((40.1 - north) / 0.001)
        cols, rows = np.meshgrid(np.arange(width) + col0, np.arange(height) + row0)
        values = (rows * 1000 + cols).astype("float32")
        transform = from_bounds(west, south, east, north, width, height)
        with MemoryFile() as memory:
            with memory.open(
                driver="GTiff", width=width, height=height, count=1, dtype="float32",
                crs="EPSG:4326", transform=transform,
            ) as out:  # fmt: skip
                out.write(values, 1)
            return httpx.Response(200, content=memory.read())

    real = httpx.Client
    monkeypatch.setattr(
        ElevationAdapter,
        "_client",
        lambda self: real(transport=httpx.MockTransport(answer)),
    )
    adapter = ElevationAdapter(states=BOTH)
    ref = adapter.refs()[1]
    out = tmp_path / "elevation_pa.raster"
    adapter._fetch_bytes(ref, out)

    head, _, body = out.read_bytes().partition(b"\n")
    header = json.loads(head)
    assert (header["width"], header["height"], header["xmin"]) == (300, 100, -80.0)
    assert len(asked) > 1
    pixels = np.frombuffer(body, dtype="<f4").reshape(100, 300)
    rows, cols = np.meshgrid(np.arange(100), np.arange(300), indexing="ij")
    assert (pixels == rows * 1000 + cols).all()
