"""A region's figures as a CSV (Milestone 31): what each row carries, what the header
says, and what is left out. Built from a fixed packet, so it needs no warehouse."""

from __future__ import annotations

import csv
import io
from datetime import date, datetime

from hip.packets.download import render_csv, render_state_csv
from hip.packets.schema import Packet, PacketSource
from tests.test_packet_uncertainty import uncertain_packet

CENSUS_NOTICE = (
    "This product uses the Census Bureau Data API but is not endorsed or certified by "
    "the Census Bureau."
)


def _licensed() -> Packet:
    """The fixture with 1.4's fields filled as the warehouse fills them, and the
    mortgage rate's owner forbidding redistribution."""
    packet = uncertain_packet()
    kinds = {"zhvi_sfr": ("modelled", "non_commercial")}

    def dressed(entry: object) -> object:
        kind, licence = kinds.get(entry.metric_id, ("survey", "public_domain"))  # type: ignore[attr-defined]
        return entry.model_copy(update={"record_type": kind, "licence_class": licence})  # type: ignore[attr-defined]

    rate = packet.levels[0].model_copy(
        update={
            "metric_id": "mortgage_rate_30y_weekly",
            "label": "30-year fixed mortgage rate",
            "record_type": "benchmark",
            "licence_class": "display_only",
            "originator": "Freddie Mac",
        }
    )
    census = packet.sources[0].model_copy(
        update={"licence_class": "public_domain", "notices": [CENSUS_NOTICE]}
    )
    zillow = PacketSource(
        source_id="zillow_zhvi",
        name="Zillow Home Value Index",
        publisher="Zillow Research",
        license="Free for non-commercial use with attribution",
        url="https://example.invalid",
        vintage="2026-08",
        fetched_at=datetime(2026, 9, 26, 12, 0),
        release_ids=[9],
        licence_class="non_commercial",
    )
    return packet.model_copy(
        update={
            "packet_version": "1.4",
            "metrics": [dressed(m) for m in packet.metrics],
            "levels": [*(dressed(v) for v in packet.levels), rate],
            "sources": [census, zillow],
        }
    )


def _read(text: str) -> tuple[list[str], list[dict[str, str]]]:
    header = [line[2:] for line in text.splitlines() if line.startswith("# ")]
    body = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
    return header, list(csv.DictReader(io.StringIO(body)))


def test_every_row_says_what_kind_of_figure_it_is_and_its_licence() -> None:
    _, rows = _read(render_csv(_licensed()))
    assert rows and all(row["kind"] and row["licence"] for row in rows)
    zillow = [row for row in rows if row["metric_id"] == "zhvi_sfr"]
    assert zillow and all(r["licence"].startswith("Non-commercial") for r in zillow)
    assert {r["kind"] for r in zillow} == {"Modelled estimate"}


def test_a_restricted_figure_is_named_in_the_header_with_its_owner() -> None:
    header, _ = _read(render_csv(_licensed()))
    restriction = next(line for line in header if line.startswith("NOT FOR COMMERCIAL"))
    assert "Home value index, single-family" in restriction
    assert "Zillow Research" in restriction


def test_a_display_only_figure_is_left_out_and_the_header_says_so() -> None:
    """Freddie Mac's terms forbid redistributing its data: shown, never handed out."""
    text = render_csv(_licensed())
    header, rows = _read(text)
    assert "mortgage_rate_30y_weekly" not in {row["metric_id"] for row in rows}
    assert any(
        line.startswith("Left out: 30-year fixed mortgage rate") for line in header
    )


def test_the_notices_the_sources_require_travel_with_the_file() -> None:
    header, _ = _read(render_csv(_licensed()))
    assert CENSUS_NOTICE in header
    assert any(
        line.startswith("Cite as: Housing Intelligence Platform")
        and "https://housingintelligence.app." in line
        for line in header
    )


def test_a_change_row_carries_both_ends_and_the_changes_margin() -> None:
    _, rows = _read(render_csv(_licensed()))
    change = next(
        r
        for r in rows
        if r["figure"] == "change over the window" and r["metric_id"] != "zhvi_sfr"
    )
    assert change["start_value"] and change["pct_change"] and change["pct_change_margin"]


def test_the_report_download_leaves_out_a_display_only_figure_and_names_it() -> None:
    """Owner's decision 2026-09-30: the Markdown report is a file to take away, like
    the CSV, so Freddie Mac's rate is left out of it, while the page still shows it."""
    from hip.packets.download import render_report

    report = render_report(_licensed())
    assert "30-year fixed mortgage rate" not in report.split("## Terms and notices")[0]
    assert "Left out: 30-year fixed mortgage rate" in report
    assert CENSUS_NOTICE in report
    assert "Not for commercial use: Home value index, single-family" in report


def test_a_page_of_display_only_figures_has_nothing_to_download() -> None:
    from hip.packets.download import has_downloadable_figures

    packet = _licensed()
    only_the_rate = packet.model_copy(
        update={
            "metrics": [],
            "levels": [v for v in packet.levels if v.licence_class == "display_only"],
        }
    )
    assert has_downloadable_figures(packet)
    assert not has_downloadable_figures(only_the_rate)


# A state's file (Milestone 64): every place's rows, the place named in front.


def _state_file() -> str:
    county = _licensed()
    town = county.model_copy(
        update={
            "region": county.region.model_copy(
                update={
                    "region_id": 2,
                    "level": "municipality",
                    "name": "Princeton",
                    "geoid": "3402160900",
                }
            )
        }
    )
    return render_state_csv(
        "NJ", "New Jersey", date(2026, 12, 11), [(town, "Mercer"), (county, None)]
    )


def test_a_state_file_names_each_rows_place_counties_first() -> None:
    _, rows = _read(_state_file())
    assert list(rows[0])[:5] == ["state", "level", "geoid", "place", "county"]
    assert rows[0]["level"] == "county" and rows[0]["county"] == ""
    towns = [r for r in rows if r["level"] == "town"]
    assert towns and {r["place"] for r in towns} == {"Princeton"}
    assert {r["county"] for r in towns} == {"Mercer"}


def test_a_state_file_has_a_place_files_rows_less_the_non_commercial_ones() -> None:
    """#509: Zillow's figures stay out of whole-state files; a place's CSV keeps them."""
    _, place_rows = _read(render_csv(_licensed()))
    _, rows = _read(_state_file())
    county_rows = [r for r in rows if r["level"] == "county"]
    kept = [r for r in place_rows if not r["licence"].startswith("Non-commercial")]
    assert len(county_rows) == len(kept) < len(place_rows)
    assert all(
        {k: v for k, v in r.items() if k in place_rows[0]} in kept for r in county_rows
    )


def test_a_state_files_header_says_what_it_leaves_out_and_carries_no_zillow_notice() -> (
    None
):
    header, _ = _read(_state_file())
    assert (
        header[0].startswith("New Jersey: every figure")
        and "Release 2026-12-11" in header[0]
    )
    assert any(
        line.startswith("Not in this file: Home value index, single-family")
        and "Zillow Research" in line
        for line in header
    )
    assert any(
        line.startswith("Left out: 30-year fixed mortgage rate") for line in header
    )
    assert CENSUS_NOTICE in header
    assert not any(line.startswith("NOT FOR COMMERCIAL") for line in header)
