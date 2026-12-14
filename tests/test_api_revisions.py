"""What changed: `fact_revision` summarised for a reader, never served row by row.

The endpoint's size must be bounded by the refreshes it covers, not by how much a
publisher revised — the first refresh that recorded revisions wrote 313,536 of them.
The synthetic tests write revisions dated 2099, into empty copies of `fact_revision` and
`method_changes` (`shadowed_warehouse`), so the served tables are never written.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from hip.api.main import app
from hip.api.routers.revisions import EXAMPLES, revision_report
from hip.warehouse.db import get_engine, probe
from tests.warehouse_scratch import shadowed_warehouse

client = TestClient(app)

pytestmark = pytest.mark.skipif(
    not probe().migrated,
    reason="needs a migrated warehouse; run `make db-up && make migrate`",
)

DAY = "2099-01-02 12:00:00+00"


@pytest.fixture
def session() -> Iterator[Session]:
    with (
        shadowed_warehouse(get_engine(), ("fact_revision", "method_changes")) as engine,
        Session(engine) as session,
    ):
        yield session


def _revise(
    session: Session,
    region_id: int,
    metric_id: str,
    period_start: date | str,
    old: float | None,
    new: float | None,
    at: str = DAY,
) -> None:
    session.execute(
        text(
            "INSERT INTO fact_revision "
            "(region_id, metric_id, period_start, old_value, new_value, revised_at) "
            "VALUES (:r, :m, :p, :old, :new, :at)"
        ),
        {
            "r": region_id,
            "m": metric_id,
            "p": period_start,
            "old": old,
            "new": new,
            "at": at,
        },
    )


def _counties_with(session: Session, metric_id: str, period_start: str) -> list[int]:
    ids = list(
        session.execute(
            text(
                "SELECT o.region_id FROM fact_metric_observation o "
                "JOIN regions r USING (region_id) "
                "WHERE o.metric_id = :m AND o.period_start = :p AND r.level = 'county' "
                "ORDER BY o.region_id LIMIT 2"
            ),
            {"m": metric_id, "p": period_start},
        ).scalars()
    )
    if len(ids) < 2:
        pytest.skip(f"needs two counties with {metric_id} for {period_start}")
    return ids


def test_a_batch_counts_each_figure_once_at_its_net_change(session: Session) -> None:
    first, second = _counties_with(session, "zhvi_sfr", "2020-01-01")
    # Revised twice in one day: counts once, from the first old value to the last new.
    _revise(session, first, "zhvi_sfr", "2020-01-01", 100.0, 110.0)
    _revise(session, first, "zhvi_sfr", "2020-01-01", 110.0, 120.0)
    # Revised there and back: no net change, so no revision at all.
    _revise(session, second, "zhvi_sfr", "2020-01-01", 100.0, 90.0)
    _revise(session, second, "zhvi_sfr", "2020-01-01", 90.0, 100.0)

    batch = revision_report(session, batches=1).batches[0]

    assert batch.revised_on == date(2099, 1, 2)
    assert batch.figures == 1
    (group,) = batch.groups
    assert (group.figures, group.places, group.rose, group.fell) == (1, 1, 1, 0)
    (place,) = group.largest
    assert (place.region_id, place.old_value, place.new_value) == (first, 100.0, 120.0)
    assert place.change == pytest.approx(0.2)
    # Labelled by the observation's own end, not the revision's start.
    assert place.period_end == date(2020, 1, 31)
    assert place.has_page


def test_a_period_still_under_way_is_its_own_group(session: Session) -> None:
    first, _ = _counties_with(session, "zhvi_sfr", "2020-01-01")
    _revise(session, first, "zhvi_sfr", "2020-01-01", 100.0, 101.0)
    # January 2099 had not ended on 2 January 2099: a month filling in, not a correction.
    _revise(session, first, "zhvi_sfr", "2099-01-01", 200.0, 202.0)

    groups = revision_report(session, batches=1).batches[0].groups

    assert [(g.metric_id, g.under_way, g.figures) for g in groups] == [
        ("zhvi_sfr", False, 1),
        ("zhvi_sfr", True, 1),
    ]


def test_examples_are_one_per_place_largest_first(session: Session) -> None:
    first, second = _counties_with(session, "zhvi_sfr", "2020-01-01")
    # Three months of one place, all moving more than the other place's one month.
    for month, new in (
        ("2020-01-01", 150.0),
        ("2020-02-01", 140.0),
        ("2020-03-01", 130.0),
    ):
        _revise(session, first, "zhvi_sfr", month, 100.0, new)
    _revise(session, second, "zhvi_sfr", "2020-01-01", 100.0, 95.0)

    (group,) = revision_report(session, batches=1).batches[0].groups

    assert len(group.largest) <= EXAMPLES
    assert [(p.region_id, p.periods) for p in group.largest] == [(first, 3), (second, 1)]
    assert group.largest[0].period_start == date(2020, 1, 1)
    assert group.median_change == pytest.approx(0.35)


def test_the_platform_s_own_figures_follow_the_publishers(session: Session) -> None:
    first, _ = _counties_with(session, "price_to_income", "2016-01-01")
    _revise(session, first, "price_to_income", "2016-01-01", 4.0, 4.4)
    _revise(session, first, "zhvi_sfr", "2020-01-01", 100.0, 101.0)

    groups = revision_report(session, batches=1).batches[0].groups

    assert [g.metric_id for g in groups] == ["zhvi_sfr", "price_to_income"]
    # An annual figure is labelled by its edition's end year.
    assert groups[1].latest_period == date(2020, 12, 31)


def test_a_revision_outlives_its_region_and_metric(session: Session) -> None:
    """`fact_revision` has no foreign keys on purpose; a removed one still counts."""
    _revise(session, -1, "a_retired_metric", "2020-01-01", 1.0, 2.0)

    (group,) = revision_report(session, batches=1).batches[0].groups

    assert (group.label, group.unit, group.source_id) == ("a_retired_metric", "", None)
    (place,) = group.largest
    assert (place.name, place.has_page) == ("region -1", False)


def test_older_batches_are_counted_not_listed(session: Session) -> None:
    first, _ = _counties_with(session, "zhvi_sfr", "2020-01-01")
    _revise(
        session, first, "zhvi_sfr", "2020-01-01", 100.0, 101.0, at="2099-01-01 12:00+00"
    )
    _revise(session, first, "zhvi_sfr", "2020-01-01", 101.0, 102.0)

    report = revision_report(session, batches=1)

    assert [b.revised_on for b in report.batches] == [date(2099, 1, 2)]
    assert report.total_batches >= 2


def test_the_endpoint_is_bounded_and_newest_first() -> None:
    body = client.get("/revisions").json()
    if not body["batches"]:
        pytest.skip("no revisions recorded yet")

    days = [b["revised_on"] for b in body["batches"]]
    assert days == sorted(days, reverse=True)
    assert len(days) <= 12
    for batch in body["batches"]:
        assert batch["figures"] == sum(g["figures"] for g in batch["groups"])
        for group in batch["groups"]:
            # A share or rate ranks by points moved, anything else relative to its
            # earlier value (Milestone 70).
            # A ratio counts as a share when both values lie in [0, 1].
            def size(p: dict, unit: str = group["unit"]) -> float | None:
                share = unit == "percent" or (
                    unit == "ratio"
                    and abs(p["old_value"] or 0) <= 1
                    and abs(p["new_value"] or 0) <= 1
                )
                key = "difference" if share else "change"
                return None if p[key] is None else abs(p[key])

            changes = [c for p in group["largest"] if (c := size(p)) is not None]
            assert changes == sorted(changes, reverse=True)
            assert len(group["largest"]) <= EXAMPLES


def test_a_recorded_method_change_labels_its_day_and_metric(session: Session) -> None:
    """Milestone 28: a figure this site recomputed is not a publisher's revision, and
    the report says so from `method_changes`, never from guessing at the releases."""
    first, _ = _counties_with(session, "zhvi_sfr", "2020-01-01")
    _revise(session, first, "zhvi_sfr", "2020-01-01", 100.0, 101.0)
    _revise(session, first, "acs_median_hh_income", "2020-01-01", 50.0, 51.0)
    session.execute(
        text(
            "INSERT INTO method_changes (changed_on, metric_id, note) "
            "VALUES (DATE '2099-01-02', 'acs_median_hh_income', 'Worked out anew.')"
        )
    )

    groups = revision_report(session, batches=1).batches[0].groups

    by_metric = {g.metric_id: g for g in groups}
    assert by_metric["acs_median_hh_income"].method_change == "Worked out anew."
    assert by_metric["zhvi_sfr"].method_change is None
    # A publisher's revisions come before this site's recomputations.
    assert [g.metric_id for g in groups] == ["zhvi_sfr", "acs_median_hh_income"]


def test_a_method_change_labels_a_rebuild_on_a_later_day_and_only_that_one(
    session: Session,
) -> None:
    """A warehouse migrated one day and rebuilt the next still labels the rebuild's
    revisions, and a revision of the same metric after that is the publisher's again."""
    first, _ = _counties_with(session, "zhvi_sfr", "2020-01-01")
    session.execute(
        text(
            "INSERT INTO method_changes (changed_on, metric_id, note) "
            "VALUES (DATE '2098-12-30', 'acs_median_hh_income', 'Worked out anew.')"
        )
    )
    _revise(session, first, "acs_median_hh_income", "2020-01-01", 50.0, 51.0)
    _revise(
        session,
        first,
        "acs_median_hh_income",
        "2021-01-01",
        60.0,
        62.0,
        at="2099-01-05 12:00:00+00",
    )

    batches = revision_report(session, batches=2).batches
    labels = {
        (batch.revised_on.isoformat(), g.metric_id): g.method_change
        for batch in batches
        for g in batch.groups
    }
    assert labels[("2099-01-02", "acs_median_hh_income")] == "Worked out anew."
    assert labels[("2099-01-05", "acs_median_hh_income")] is None


def test_a_place_lists_only_its_shown_figures_that_changed(session: Session) -> None:
    """`/regions/{id}/revisions` (#410): each metric's newest period only, at its net
    change, and nothing that changed back to where it started."""
    from hip.api.routers.revisions import region_revisions

    latest, earlier = session.execute(
        text(
            "SELECT max(period_start), min(period_start) FROM fact_metric_observation "
            "WHERE region_id = 224 AND metric_id = 'zhvi_sfr'"
        )
    ).one()
    _revise(session, 224, "zhvi_sfr", latest, 900_000, 910_000, "2099-01-01 12:00:00+00")
    _revise(session, 224, "zhvi_sfr", latest, 910_000, 920_000)
    _revise(session, 224, "zhvi_sfr", earlier, 100_000, 200_000)  # not shown: older
    shown = {f.metric_id: f for f in region_revisions(224, session).figures}
    figure = shown["zhvi_sfr"]
    assert (figure.first_value, figure.latest_value, figure.revisions) == (
        900_000,
        920_000,
        2,
    )
    assert figure.period_start == latest and figure.last_revised_on == date(2099, 1, 2)
    _revise(session, 224, "zhvi_sfr", latest, 920_000, 900_000, "2099-01-03 12:00:00+00")
    assert "zhvi_sfr" not in {f.metric_id for f in region_revisions(224, session).figures}


def test_a_share_ranks_by_points_and_every_place_carries_its_state() -> None:
    """Milestone 70: 0.0% → 0.3% must not outrank 40% → 60% because it started near
    zero, and with two states "Somerset County" needs its state."""
    body = client.get("/revisions").json()
    if not body["batches"]:
        pytest.skip("no revisions recorded yet")
    for batch in body["batches"]:
        for group in batch["groups"]:
            for place in group["largest"]:
                if place["old_value"] is not None and place["new_value"] is not None:
                    assert place["difference"] == pytest.approx(
                        place["new_value"] - place["old_value"]
                    )
                if place["level"] in ("county", "municipality", "zip"):
                    assert place["state"] in ("NJ", "PA")
