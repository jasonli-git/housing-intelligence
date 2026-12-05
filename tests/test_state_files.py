"""`hip publish`'s state files (Milestone 64): read back from the packets it wrote."""

from __future__ import annotations

from datetime import date

from hip.publish import state_file_path, write_state_files
from tests.test_download import _licensed


def test_each_state_gets_one_file_from_its_places_packets(tmp_path) -> None:
    county = _licensed()
    other = county.model_copy(
        update={
            "region": county.region.model_copy(
                update={"region_id": 7, "state_code": "PA"}
            )
        }
    )
    tract = county.model_copy(
        update={
            "region": county.region.model_copy(update={"region_id": 8, "level": "tract"})
        }
    )
    for packet in (county, other, tract):
        path = tmp_path / "regions" / str(packet.region.region_id) / "packet" / "5y.json"
        path.parent.mkdir(parents=True)
        path.write_text(packet.model_dump_json())

    artifacts = write_state_files(
        tmp_path, ["NJ"], {"NJ": "New Jersey"}, {}, date(2026, 12, 11)
    )

    assert (
        [a.path for a in artifacts]
        == [state_file_path("NJ")]
        == ["downloads/housing-nj.csv"]
    )
    body = (tmp_path / artifacts[0].path).read_text()
    places = {
        line.split(",")[2]
        for line in body.splitlines()[1:]
        if not line.startswith(("#", "state,"))
    }
    # Only New Jersey's place, and not the tract, a level with no page.
    assert places == {county.region.geoid}
    assert artifacts[0].bytes == len(body.encode())


def test_the_sites_column_guide_names_every_column_in_order() -> None:
    """`/data` explains each column; `web/lib/downloadColumns.ts` must list them all."""
    import re
    from pathlib import Path

    from hip.packets.download import STATE_COLUMNS

    guide = (
        Path(__file__).resolve().parent.parent / "web/lib/downloadColumns.ts"
    ).read_text()
    assert tuple(re.findall(r'\{ name: "([a-z_]+)"', guide)) == STATE_COLUMNS
