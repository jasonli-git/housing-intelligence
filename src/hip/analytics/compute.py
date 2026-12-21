"""Derived analytics: change over time, affordability, and rankings.

`window` is a reserved word in Postgres. The column exists because SQLAlchemy quoted
it when creating the table, so every hand-written reference must quote it as well.

Changes and ratios run in Postgres, where their facts already live. Rank ranges use
an exact sorted counting tree in Python (#403), avoiding the pairwise SQL self-join;
only ranking inputs and the resulting counts cross that boundary.

Every derived table is rebuilt in full. They are cheap to recompute and expensive to
reason about when stale, so `analyze` truncates rather than updating incrementally.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from itertools import groupby

from sqlalchemy import Connection, Engine, text

from hip.analytics.rank_ranges import significance_counts
from hip.config import load_metrics

# Change windows, as (label, years). `since_2019` is anchored rather than relative: it
# is the pre-pandemic baseline most housing analysis reaches for.
RELATIVE_WINDOWS: tuple[tuple[str, int], ...] = (
    ("1y", 1),
    ("3y", 3),
    ("5y", 5),
    ("10y", 10),
)
ANCHOR_WINDOWS: tuple[tuple[str, date], ...] = (("since_2019", date(2019, 1, 1)),)

# How far an observation may sit from the requested window start and still be used.
# Sources have different frequencies — ACS is annual, Zillow monthly, FHFA quarterly —
# so an exact date match would silently drop every annual metric. Beyond this the window
# would be a different span than its label claims, which is worse than no row.
TOLERANCE_DAYS = 400


@dataclass
class AnalyticsResult:
    changes: int = 0
    rankings: int = 0
    value_rankings: int = 0
    # Ranks given the range they could plausibly hold (Milestone 28).
    rank_ranges: int = 0
    derived_observations: dict[str, int] = field(default_factory=dict)
    pruned_releases: int = 0


# (computed metric, monthly numerator, annual denominator, multiplier). Its inputs are
# declared again in `config/metrics.yml`, where each ratio's licence is inherited from
# them (ARCHITECTURE #269); `tests/test_licences.py` holds the two to the same pairs.
RATIOS: tuple[tuple[str, str, str, float], ...] = (
    ("price_to_income", "zhvi_sfr", "acs_median_hh_income", 1.0),
    ("rent_to_income", "zori_all", "acs_median_hh_income", 12.0),
    ("price_to_ami", "zhvi_sfr", "hud_area_median_income", 1.0),
    ("fmr_to_income", "hud_fmr_2br", "acs_median_hh_income", 12.0),
    # Milestone 39: a year's net homes added per 1,000 homes standing, against the ACS
    # edition ending that year. The numerator is already annual, so its year's mean is
    # itself; the margin is the housing count's, carried as for income.
    ("nj_net_units_per_1000", "nj_net_units_added", "acs_housing_units", 1000.0),
)

# (computed metric, numerator over a window, annual denominator, multiplier): a ratio
# whose numerator spans several years, paired with the edition ending the same year as
# its window, so sales 2022-2024 meet income 2020-2024 and the newest lands in the year
# price_to_income's does. The window still open (2024 to mid-2026) waits for its edition.
# Its own family, never mixed into the ratios above (ARCHITECTURE #416).
WINDOW_RATIOS: tuple[tuple[str, str, str, float], ...] = (
    ("sale_price_to_income", "sr1a_median_sale_price", "acs_median_hh_income", 1.0),
)

# (computed metric, count over a window, stock, multiplier): a count spread over the
# years its window spans, per unit of a stock. Milestone 49's market turnover is usable
# one- to four-family sales a year per 1,000 class-2 parcels — the same property class on
# both sides, so a sale and a home it could be are counted the same way. MOD-IV is one
# current snapshot, so every window divides by today's stock; the stock moves a few
# tenths of a percent a year, far less than turnover does (ARCHITECTURE #328).
RATES: tuple[tuple[str, str, str, float], ...] = (
    ("sr1a_turnover_per_1000", "sr1a_sales_count", "modiv_residential_parcels", 1000.0),
)


# (computed metric, yearly count, stock, multiplier, years, level): a count a year over
# the last `years` complete years, per unit of the newest stock, for one level. M72's
# flood figure for the 50-state comparison: a ten-year mean, because one year's claims
# follow one storm. A year with no row had none paid (the claims dataset is complete).
WINDOW_RATES: tuple[tuple[str, str, str, float, int, str], ...] = (
    (
        "fema_flood_claims_per_1000",
        "fema_flood_claims",
        "acs_housing_units",
        1000.0,
        10,
        "state",
    ),
)


def unranked_metrics() -> list[str]:
    """Metrics that are neither changed nor ranked (`ranked: false` in metrics.yml).

    The costs Milestone 33 reads from the Census's brackets have no margin, so ranking
    them would place regions more exactly than the survey can (SPEC principle 12), and a
    change between two of them would claim a precision neither has. They are inputs to
    a reader's cost of owning, shown as levels, not standings (ARCHITECTURE #279).
    """
    return [m for m, metric in load_metrics().items() if not metric.ranked]


def state_ranked_metrics() -> list[str]:
    """Unranked metrics ranked among the 50 states all the same (`ranked_states`)."""
    return [m for m, metric in load_metrics().items() if metric.ranked_states]


def unchanged_metrics() -> list[str]:
    """Metrics given no change over a window: the unranked, and the flows ranked by
    level alone (`changed: false` in metrics.yml, Milestone 39)."""
    metrics = load_metrics()
    return [m for m, metric in metrics.items() if not (metric.ranked and metric.changed)]


def survey_metrics() -> list[str]:
    """Metrics measured by a survey (`record_type: survey`), whose editions are annual,
    and the ratios this platform divides by one, which inherit its editions.

    A change in one is never measured over less than its label says (#282): an edition
    a year short of the window's start is not a substitute for the one at it, because
    the two editions it would compare share more of their sample than the label admits.
    Milestone 34's ZCTAs, which begin at the 2020 edition, are where this would have
    shown first: a five-year change for every ZIP, measured over four.
    """
    surveyed = {
        m for m, metric in load_metrics().items() if metric.record_type == "survey"
    }
    return sorted(
        surveyed
        | {ratio for ratio, _, over, _ in RATIOS + WINDOW_RATIOS if over in surveyed}
    )


def rebuild(engine: Engine) -> AnalyticsResult:
    """Recompute every derived table. Idempotent."""
    result = AnalyticsResult()
    unranked = unranked_metrics()
    with engine.begin() as conn:
        result.derived_observations = _affordability(conn)
        result.pruned_releases = _prune_orphan_derived_releases(conn)
        result.changes = _changes(conn, unchanged_metrics(), survey_metrics())
        # One TRUNCATE for both bases, so the two ranking passes cannot half-rebuild
        # the table and leave a stale basis behind.
        conn.execute(text("TRUNCATE region_rankings"))
        result.rankings = _rankings(conn)
        result.value_rankings = _value_rankings(conn, unranked, survey_metrics())
        result.rank_ranges = _rank_ranges(conn)
    return result


def _affordability(conn: object) -> dict[str, int]:
    """Write affordability ratios as ordinary facts under the `hip_derived` source.

    Zillow is monthly and ACS annual, so the Zillow side is averaged over the ACS
    vintage year. Averaging rather than picking December smooths a single odd month
    without pretending to more precision than the annual denominator supports.

    The rows are computed into a temporary table *before* the release is created,
    because the release is content-addressed over exactly these values (#73). Writing
    the release first would mean hashing the clock instead of the data.
    """
    conn.execute(  # type: ignore[attr-defined]
        text(
            """
            CREATE TEMP TABLE derived_facts (
                region_id    bigint           NOT NULL,
                metric_id    text             NOT NULL,
                period_start date             NOT NULL,
                period_end   date             NOT NULL,
                value        double precision NOT NULL,
                -- Milestone 28: the survey income's margin carried through the ratio.
                -- NULL where the denominator has none (HUD's AMI is not a survey
                -- estimate) or the income's own margin is unknown.
                margin_of_error double precision
            ) ON COMMIT DROP
            """
        )
    )

    counts: dict[str, int] = {}
    # (computed metric, monthly numerator, annual denominator, multiplier).
    # price_to_ami uses HUD's published area median income rather than the ACS survey
    # estimate, so the same question can be asked against a policy benchmark.
    #
    # fmr_to_income (Milestone 21) puts HUD's two-bedroom Fair Market Rent where
    # rent_to_income puts Zillow's observed rent. An FMR is dated as its fiscal year, so
    # the year it is grouped under is the one its 1 October start falls in: FY2024 took
    # effect in October 2023 and meets the ACS vintage ending 2023. FMRs exist only for
    # counties, so the join yields county rows and nothing is allocated downward.
    for metric_id, numerator, denominator, multiplier in RATIOS:
        computed = conn.execute(  # type: ignore[attr-defined]
            text(
                """
                INSERT INTO derived_facts
                    (region_id, metric_id, period_start, period_end, value,
                     margin_of_error)
                SELECT income.region_id, :metric_id,
                       income.period_start, income.period_end,
                       -- Rounded, and computed in `numeric` throughout. Both halves
                       -- are required for the value to be reproducible; see the
                       -- averaging note below. Six decimal places on a ratio that
                       -- lives between about 1 and 20 is four more than the annual
                       -- denominator can support, so nothing a reader sees moves.
                       round(
                           (num.annual_value * CAST(:multiplier AS numeric))
                               / income.value::numeric,
                           6
                       )::double precision,
                       -- The ratio times the income's relative margin: the numerator
                       -- (Zillow's index, HUD's rent) publishes no sampling error, so
                       -- the income's is the ratio's whole margin. Numeric and rounded
                       -- for the same reason as the value above.
                       round(
                           (num.annual_value * CAST(:multiplier AS numeric))
                               / income.value::numeric
                               * income.margin_of_error::numeric
                               / income.value::numeric,
                           6
                       )::double precision
                FROM fact_metric_observation income
                JOIN (
                    SELECT region_id,
                           date_trunc('year', period_start)::date AS yr,
                           -- `avg(value::numeric)`, not `avg(value)`. Floating-point
                           -- addition is not associative, so an average over
                           -- `double precision` depends on the order the executor
                           -- happens to aggregate rows in — which changes when `load`
                           -- rewrites the heap or the planner picks a parallel scan.
                           -- Measured on 2026-09-06: 19,027 of 24,956 (region, year)
                           -- groups differ between the two, in the last one or two
                           -- significant digits. That was enough to move the
                           -- content-addressed derived vintage on every single
                           -- pipeline run over an unchanged warehouse (four runs, four
                           -- digests), which marked all 21 explanations stale every
                           -- time and dirtied all 21 committed reports. #73 fixed the
                           -- half of this that was in `analyze`; this is the half that
                           -- was in the arithmetic. `numeric` is exact decimal, so the
                           -- sum is order-independent.
                           avg(value::numeric) AS annual_value
                    FROM fact_metric_observation
                    WHERE metric_id = :numerator
                    GROUP BY 1, 2
                ) num
                  ON num.region_id = income.region_id
                 AND num.yr = date_trunc('year', income.period_end)::date
                WHERE income.metric_id = :denominator
                  AND income.value > 0
                """
            ),
            {
                "metric_id": metric_id,
                "numerator": numerator,
                "denominator": denominator,
                "multiplier": multiplier,
            },
        ).rowcount
        counts[metric_id] = int(computed)

    for metric_id, numerator, denominator, multiplier in WINDOW_RATIOS:
        computed = conn.execute(  # type: ignore[attr-defined]
            text(
                """
                INSERT INTO derived_facts
                    (region_id, metric_id, period_start, period_end, value,
                     margin_of_error)
                SELECT income.region_id, :metric_id,
                       income.period_start, income.period_end,
                       -- Numeric and rounded, and the income's relative margin carried
                       -- as the whole margin, exactly as the ratios above: a median of
                       -- recorded sales publishes no sampling error.
                       round(
                           num.value::numeric * CAST(:multiplier AS numeric)
                               / income.value::numeric,
                           6
                       )::double precision,
                       round(
                           num.value::numeric * CAST(:multiplier AS numeric)
                               / income.value::numeric
                               * income.margin_of_error::numeric
                               / income.value::numeric,
                           6
                       )::double precision
                FROM fact_metric_observation income
                JOIN fact_metric_observation num
                  ON num.region_id = income.region_id
                 AND num.metric_id = :numerator
                 AND date_trunc('year', num.period_end)
                     = date_trunc('year', income.period_end)
                WHERE income.metric_id = :denominator
                  AND income.value > 0
                """
            ),
            {
                "metric_id": metric_id,
                "numerator": numerator,
                "denominator": denominator,
                "multiplier": multiplier,
            },
        ).rowcount
        counts[metric_id] = int(computed)

    for metric_id, count, stock, multiplier in RATES:
        computed = conn.execute(  # type: ignore[attr-defined]
            text(
                """
                INSERT INTO derived_facts
                    (region_id, metric_id, period_start, period_end, value,
                     margin_of_error)
                SELECT n.region_id, :metric_id, n.period_start, n.period_end,
                       -- Per year of the window by its days, because the window still
                       -- open ends at the newest deed rather than on a year's end: the
                       -- 2024 window held thirty months on 2026-10-07. Numeric and
                       -- rounded, as the ratios above, so the release digest is stable.
                       round(
                           n.value::numeric * 365.25
                               / (n.period_end - n.period_start + 1)
                               / s.value::numeric * CAST(:multiplier AS numeric),
                           6
                       )::double precision,
                       NULL
                FROM fact_metric_observation n
                JOIN (
                    -- The newest snapshot of the stock: MOD-IV holds one.
                    SELECT DISTINCT ON (region_id) region_id, value
                    FROM fact_metric_observation
                    WHERE metric_id = :stock
                    ORDER BY region_id, period_start DESC
                ) s ON s.region_id = n.region_id
                WHERE n.metric_id = :count
                  AND s.value > 0
                """
            ),
            {
                "metric_id": metric_id,
                "count": count,
                "stock": stock,
                "multiplier": multiplier,
            },
        ).rowcount
        counts[metric_id] = int(computed)

    for metric_id, count, stock, multiplier, years, level in WINDOW_RATES:
        computed = conn.execute(  # type: ignore[attr-defined]
            text(
                """
                INSERT INTO derived_facts
                    (region_id, metric_id, period_start, period_end, value,
                     margin_of_error)
                WITH span AS (
                    SELECT make_date(CAST(:last AS int) - :years + 1, 1, 1) AS first,
                           make_date(CAST(:last AS int), 12, 31) AS final
                )
                SELECT r.region_id, :metric_id, span.first, span.final,
                       round(
                           coalesce(sum(n.value), 0)::numeric / :years
                               / s.value::numeric * CAST(:multiplier AS numeric),
                           6
                       )::double precision,
                       NULL
                FROM regions r
                CROSS JOIN span
                JOIN (
                    SELECT DISTINCT ON (region_id) region_id, value
                    FROM fact_metric_observation
                    WHERE metric_id = :stock
                    ORDER BY region_id, period_start DESC
                ) s ON s.region_id = r.region_id
                LEFT JOIN fact_metric_observation n
                  ON n.region_id = r.region_id AND n.metric_id = :count
                 AND n.period_start >= span.first AND n.period_end <= span.final
                WHERE r.level = CAST(:level AS region_level) AND s.value > 0
                  -- Only where the count reaches the window's last year, so a state
                  -- whose claims were never read is not published as having none.
                  AND EXISTS (
                      SELECT 1 FROM fact_metric_observation c
                      WHERE c.region_id = r.region_id AND c.metric_id = :count
                        AND c.period_end >= span.final
                  )
                GROUP BY r.region_id, span.first, span.final, s.value
                """
            ),
            {
                "metric_id": metric_id,
                "count": count,
                "stock": stock,
                "multiplier": multiplier,
                "years": years,
                "level": level,
                "last": date.today().year - 1,
            },
        ).rowcount
        counts[metric_id] = int(computed)

    release_id = _derived_release(conn)

    conn.execute(  # type: ignore[attr-defined]
        text(
            """
            INSERT INTO fact_metric_observation
                (region_id, metric_id, period_start, period_end, value,
                 release_id, match_method, margin_of_error)
            SELECT region_id, metric_id, period_start, period_end, value,
                   :release_id, 'derived', margin_of_error
            FROM derived_facts
            ON CONFLICT (region_id, metric_id, period_start) DO UPDATE SET
                value = EXCLUDED.value,
                release_id = EXCLUDED.release_id,
                match_method = EXCLUDED.match_method,
                margin_of_error = EXCLUDED.margin_of_error
            """
        ),
        {"release_id": release_id},
    )
    return counts


def _derived_release(conn: object) -> int:
    """Get or create the `hip_derived` release for the rows in ``derived_facts``.

    Content-addressed, exactly like a downloaded file (ARCHITECTURE #10): the release
    is identified by a digest of the values it carries, so an `analyze` run over an
    unchanged warehouse reuses the existing row instead of minting a new one.

    That is what keeps the packet contract's central claim true. A packet carries no
    wall-clock field (#44) so that its hash changes when the data changes and at no
    other time — but the release this function returns is quoted in every packet's
    `sources[]` block and on every derived metric, so a run-stamped release made the
    hash move on every run regardless of the numbers. Every stored explanation was
    marked stale by the next pipeline run, and all 21 committed county reports showed a
    provenance diff with no figure behind it.

    `vintage` is the digest prefix rather than a date because a derived release has no
    upstream vintage to name, and the raw tier already addresses releases by
    `sha256[:16]`.
    """
    digest = str(
        conn.execute(  # type: ignore[attr-defined]
            text(
                """
                SELECT encode(sha256(convert_to(coalesce(string_agg(
                           region_id || '|' || metric_id || '|' || period_start || '|'
                               || period_end || '|' || value || '|'
                               || coalesce(margin_of_error::text, ''),
                           chr(10) ORDER BY metric_id, region_id, period_start
                       ), ''), 'UTF8')), 'hex')
                FROM derived_facts
                """
            )
        ).scalar_one()
    )
    rows = int(
        conn.execute(  # type: ignore[attr-defined]
            text("SELECT count(*) FROM derived_facts")
        ).scalar_one()
    )

    params = {"vintage": digest[:16], "digest": digest, "rows": rows}
    conn.execute(  # type: ignore[attr-defined]
        text(
            """
            INSERT INTO source_releases
                (source_id, layer, vintage, fetched_at, file_sha256, row_count)
            VALUES ('hip_derived', 'analytics', :vintage, now(), :digest, :rows)
            ON CONFLICT (source_id, layer, vintage, file_sha256) DO NOTHING
            """
        ),
        params,
    )
    return int(
        conn.execute(  # type: ignore[attr-defined]
            text(
                """
                SELECT release_id FROM source_releases
                WHERE source_id = 'hip_derived' AND layer = 'analytics'
                  AND vintage = :vintage AND file_sha256 = :digest
                """
            ),
            params,
        ).scalar_one()
    )


def _prune_orphan_derived_releases(conn: object) -> int:
    """Delete `hip_derived` releases no fact references any more.

    Derived releases are as disposable as the tables around them: one that no
    observation cites records that an `analyze` run happened and nothing else. Before
    #73 every run minted one, so they accumulated one per pipeline run forever and
    `GET /sources` listed them all.

    Scoped to `hip_derived` and to genuinely unreferenced rows, so this can never drop
    provenance a fact depends on — and it is the only DELETE in the analytics rebuild.

    **"Referenced" includes `fact_revision`**, which Milestone 29 added and this missed
    on its first pass. A revision row names the release on each side of a figure that
    moved, and that is the whole point of recording it; deleting the release left the
    numbers with nothing to trace them to. Measured on the first refresh under the new
    table: 2,936 revision rows already pointed at `old_release_id` values this delete
    had removed — every derived metric, 2,435 of them `price_to_income`.
    """
    return int(
        conn.execute(  # type: ignore[attr-defined]
            text(
                """
                DELETE FROM source_releases sr
                WHERE sr.source_id = 'hip_derived'
                  AND NOT EXISTS (
                      SELECT 1 FROM fact_metric_observation f
                      WHERE f.release_id = sr.release_id
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM fact_revision r
                      WHERE r.old_release_id = sr.release_id
                         OR r.new_release_id = sr.release_id
                  )
                """
            )
        ).rowcount
    )


def _changes(conn: object, unranked: list[str], survey: list[str]) -> int:
    """Percentage change and CAGR from the latest observation back to each window."""
    conn.execute(text("TRUNCATE fact_metric_change"))  # type: ignore[attr-defined]

    relative = ", ".join(
        f"('{label}', make_interval(years => {years}))"
        for label, years in RELATIVE_WINDOWS
    )
    anchors = ", ".join(f"('{label}', DATE '{start}')" for label, start in ANCHOR_WINDOWS)

    return int(
        conn.execute(  # type: ignore[attr-defined]
            text(
                f"""
                INSERT INTO fact_metric_change
                    (region_id, metric_id, "window", window_start, window_end,
                     start_value, end_value, pct_change, cagr, pct_change_margin,
                     start_margin, end_margin)
                -- Anchored on period_end, not period_start. An ACS 5-year estimate
                -- starts four years before it ends, so anchoring on period_start
                -- labels a comparison of the 2019 and 2023 vintages as "2015 to
                -- 2019" — understating the real separation and mislabelling the row.
                WITH latest AS (
                    SELECT region_id, metric_id, max(period_end) AS end_period
                    FROM fact_metric_observation
                    WHERE NOT (metric_id = ANY(:unranked))
                    GROUP BY 1, 2
                ),
                -- DISTINCT ON because the fact table is keyed on period_start:
                -- nothing stops two observations sharing an end date, and two rows
                -- here would carry two different end_values into every window. The
                -- packet assembler guards the same join for the same reason.
                ends AS (
                    SELECT DISTINCT ON (f.region_id, f.metric_id)
                           f.region_id, f.metric_id, f.period_end AS window_end,
                           f.value AS end_value, f.margin_of_error AS end_margin
                    FROM fact_metric_observation f
                    JOIN latest l USING (region_id, metric_id)
                    WHERE f.period_end = l.end_period
                    ORDER BY f.region_id, f.metric_id, f.period_start DESC
                ),
                targets AS (
                    SELECT e.*, w.label, (e.window_end - w.span)::date AS target,
                           true AS relative
                    FROM ends e CROSS JOIN (VALUES {relative}) w(label, span)
                    UNION ALL
                    SELECT e.*, a.label, a.target, false
                    FROM ends e CROSS JOIN (VALUES {anchors}) a(label, target)
                ),
                picked AS (
                    SELECT DISTINCT ON (t.region_id, t.metric_id, t.label)
                           t.region_id, t.metric_id, t.label,
                           s.period_end AS window_start, s.value AS start_value,
                           s.margin_of_error AS start_margin,
                           t.window_end, t.end_value, t.end_margin
                    FROM targets t
                    JOIN fact_metric_observation s
                      ON s.region_id = t.region_id AND s.metric_id = t.metric_id
                    WHERE abs(s.period_end - t.target) <= {TOLERANCE_DAYS}
                      -- A survey's fixed-length window never starts late (#282): an
                      -- edition a year after the target would make a "5y" change four
                      -- years long. Anchored windows keep the tolerance, since the 2019
                      -- edition ends in December and "since 2019" starts in January.
                      AND NOT (t.relative AND t.metric_id = ANY(:survey)
                               AND s.period_end > t.target + 31)
                    -- The trailing two keys are what make this reproducible (#77).
                    -- Distance alone is not a total order: a target sitting between
                    -- two observations is equidistant from both, which is 5,606 of
                    -- the groups in New Jersey alone. `DISTINCT ON` then picked
                    -- whichever row the scan reached first, so `window_start`,
                    -- `start_value`, `pct_change` and `cagr` could all differ between
                    -- two runs over identical data — and the row count with them,
                    -- because the `window_end > window_start` filter below drops the
                    -- later candidate and not the earlier one. Ties resolve to the
                    -- older observation, so a window is never shorter than its label.
                    ORDER BY t.region_id, t.metric_id, t.label,
                             abs(s.period_end - t.target), s.period_end, s.period_start
                )
                SELECT region_id, metric_id, label, window_start, window_end,
                       start_value, end_value,
                       100.0 * (end_value - start_value) / abs(start_value),
                       -- CAGR is only meaningful when both ends share a sign and the
                       -- span is at least a year; net migration can be negative.
                       CASE WHEN start_value > 0 AND end_value > 0
                             AND window_end - window_start >= 365
                            THEN 100.0 * (
                                power(end_value / start_value,
                                      365.0 / (window_end - window_start)) - 1
                            ) END,
                       -- Milestone 28: the Census's margin for a ratio of two estimates,
                       -- end over start, in the percentage points the change is stated
                       -- in. It treats the two as independent, which holds for the
                       -- default five-year window (the two editions share no sample)
                       -- and overstates nothing the existing caveat on shorter,
                       -- overlapping windows does not already warn about.
                       CASE WHEN start_margin IS NOT NULL AND end_margin IS NOT NULL
                            THEN 100.0 * sqrt(
                                end_margin ^ 2
                                + (end_value / start_value) ^ 2 * start_margin ^ 2
                            ) / abs(start_value) END,
                       -- Each end's own margin, for a page that shows the two figures
                       -- (migration 0018): from the observations compared, so never
                       -- another period's.
                       start_margin, end_margin
                FROM picked
                WHERE start_value <> 0 AND window_end > window_start
                """
            ),
            {"unranked": unranked, "survey": survey},
        ).rowcount
    )


def _rankings(conn: object) -> int:
    """Rank regions within their own level and state for each metric and window.

    Within the state (Milestone 63, owner 2026-11-21): a Pennsylvania town ranks among
    Pennsylvania's towns, so a second state changes none of New Jersey's ranks. A state
    is the only one of its level in its state, so states are not ranked.

    Ranked on `pct_change`, not the raw value: "fastest rising" is the question a
    ranking answers, and comparing a county's home value to a ZIP's would be
    meaningless anyway. Direction comes from the metric, so rank 1 is always the
    better end where "better" is defined.
    """
    return int(
        conn.execute(  # type: ignore[attr-defined]
            text(
                """
                INSERT INTO region_rankings
                    (metric_id, level, basis, "window", region_id, value,
                     rank, of, percentile, margin_of_error, ties)
                WITH ranked AS (
                    SELECT c.metric_id, r.level::text AS level, c."window", c.region_id,
                           c.pct_change AS value, c.pct_change_margin AS margin,
                           -- A state ranks among the 50 (Milestone 72).
                           CASE WHEN r.level = 'state' THEN 'US'
                                ELSE r.state_code END AS state_code,
                           rank() OVER (
                               PARTITION BY c.metric_id, r.level,
                                            CASE WHEN r.level = 'state' THEN 'US'
                                                 ELSE r.state_code END,
                                            c."window"
                               ORDER BY CASE WHEN m.direction = 'lower_is_better'
                                             THEN c.pct_change
                                             ELSE -c.pct_change END
                           ) AS rank,
                           count(*) OVER (
                               PARTITION BY c.metric_id, r.level,
                                            CASE WHEN r.level = 'state' THEN 'US'
                                                 ELSE r.state_code END,
                                            c."window"
                           ) AS of
                    FROM fact_metric_change c
                    JOIN regions r ON r.region_id = c.region_id
                    JOIN metrics m ON m.metric_id = c.metric_id
                )
                SELECT metric_id, level, 'change', "window", region_id, value, rank, of,
                       CASE WHEN of > 1
                            THEN 100.0 * (of - rank) / (of - 1)
                            ELSE 100.0 END,
                       -- The margin of the value ranked (migration 0018), which
                       -- `_rank_ranges` tests differences with and `/rankings` shows.
                       margin,
                       -- How many share this rank (migration 0037).
                       count(*) OVER (
                           PARTITION BY metric_id, level, state_code, "window", rank
                       )
                FROM ranked
                -- A ranking over one region is not a ranking.
                WHERE of > 1
                """
            )
        ).rowcount
    )


# A survey figure whose 90% margin is more than this share of the figure is left out of
# a value ranking: $142 ± $128 says almost nothing about where a town stands (owner,
# 2026-11-09). The figure itself is still published and shown with its margin.
UNCERTAIN_SHARE = 0.5


def _value_rankings(conn: object, unranked: list[str], survey: list[str]) -> int:
    """Rank regions by their most recent observed value, within their level and state.

    A state ranks among the 50 states rather than alone (Milestone 72): its group is `US`.
    A metric marked `ranked_states` is ranked there though unranked everywhere else.

    The question "which municipality has the highest assessed value" is different from
    "which rose fastest", and until Milestone 7 the warehouse could only answer the
    second. A snapshot source such as MOD-IV has no change at all, so without this its
    metrics would load correctly and then be invisible to every ranked view.

    `window` is the literal 'latest' rather than a span, because a level has no span.
    `basis` is what actually distinguishes these rows (migration 0006).

    A survey metric ranks one edition (owner, 2026-11-09): the newest its level has. A
    place the newest edition publishes nothing for is left out rather than ranked on an
    older one, which the map labelled with the newest edition's years — 58 of New
    Jersey's 522 two-bedroom rents were older, back to 2015-2019. So is a figure whose
    margin is over `UNCERTAIN_SHARE` of it. Both stay in the facts, on the place's page
    and in its packet, unranked; `/rankings` lists them as left out.
    """
    return int(
        conn.execute(  # type: ignore[attr-defined]
            text(
                """
                INSERT INTO region_rankings
                    (metric_id, level, basis, "window", region_id, value,
                     rank, of, percentile, margin_of_error, ties)
                WITH latest AS (
                    SELECT DISTINCT ON (f.region_id, f.metric_id)
                           f.region_id, f.metric_id, f.value, f.margin_of_error,
                           f.period_end
                    FROM fact_metric_observation f
                    WHERE NOT (f.metric_id = ANY(:unranked))
                       OR (f.metric_id = ANY(:states_too)
                           AND EXISTS (
                               SELECT 1 FROM regions s
                               WHERE s.region_id = f.region_id AND s.level = 'state'
                           ))
                    ORDER BY f.region_id, f.metric_id, f.period_end DESC
                ),
                leveled AS (
                    SELECT l.*, r.level,
                           CASE WHEN r.level = 'state' THEN 'US'
                                ELSE r.state_code END AS state_code,
                           max(l.period_end) OVER (
                               PARTITION BY l.metric_id, r.level,
                                            CASE WHEN r.level = 'state' THEN 'US'
                                                 ELSE r.state_code END
                           ) AS newest
                    FROM latest l
                    JOIN regions r ON r.region_id = l.region_id
                ),
                kept AS (
                    SELECT * FROM leveled
                    WHERE NOT (metric_id = ANY(:survey))
                       OR (period_end = newest
                           AND (margin_of_error IS NULL
                                OR margin_of_error <= :share * abs(value)))
                ),
                ranked AS (
                    SELECT l.metric_id, l.level::text AS level, l.region_id, l.value,
                           l.margin_of_error AS margin, l.state_code,
                           rank() OVER (
                               PARTITION BY l.metric_id, l.level, l.state_code
                               -- Same convention as change rankings: rank 1 is the
                               -- better end wherever the metric defines one. A
                               -- `neutral` metric ranks largest first, which is
                               -- presentation rather than judgment.
                               ORDER BY CASE WHEN m.direction = 'lower_is_better'
                                             THEN l.value ELSE -l.value END
                           ) AS rank,
                           count(*) OVER (
                               PARTITION BY l.metric_id, l.level, l.state_code
                           ) AS of
                    FROM kept l
                    JOIN metrics m ON m.metric_id = l.metric_id
                )
                SELECT metric_id, level, 'value', 'latest', region_id, value, rank, of,
                       CASE WHEN of > 1
                            THEN 100.0 * (of - rank) / (of - 1)
                            ELSE 100.0 END,
                       -- From the row the value came from (migration 0018).
                       margin,
                       count(*) OVER (PARTITION BY metric_id, level, state_code, rank)
                FROM ranked
                WHERE of > 1
                """
            ),
            {
                "unranked": unranked,
                "states_too": state_ranked_metrics(),
                "survey": survey,
                "share": UNCERTAIN_SHARE,
            },
        ).rowcount
    )


def _rank_ranges(conn: Connection) -> int:
    """The ranks each region could plausibly hold, given everyone's margins of error.

    A rank from survey estimates claims more than the survey knows: "9th of 21" when
    the Census's own margins cannot tell ninth from fifth. So a region moves ahead of
    another only where the two differ significantly — by the Census's test at 90%,
    |difference| greater than the square root of the sum of the two squared 90%
    margins (ACS General Handbook, chapter 7) — and its range runs from one ahead of
    everyone significantly better to one behind everyone significantly worse. The
    roadmap's sketch was overlapping intervals, a stricter test that calls many real
    differences ties; this is the one the Census publishes. The margins are each
    ranking's own `margin_of_error`, stored with the value it ranked (migration 0018).

    Only groups where some region has a margin get a range: a Zillow or MOD-IV rank is
    a place, as it always was. Inside such a group a region whose own margin is unknown
    — a Census special code — is significantly different from no one, so its range is
    the whole cohort: it cannot be placed, and says so.

    Always contains the rank itself (`ck_region_rankings_rank_range`): the significant
    betters are a subset of those ranked ahead, and the significant worses of those
    behind.

    #403: sorted trees conservatively count/exclude whole branches using their value
    and squared-margin bounds, then apply this same sqrt test at unresolved leaves.
    This is neither interval overlap nor an approximate rank. Unknown-margin rivals
    never count; a group with no known margins (or no rivals) is left untouched.
    """
    rows = conn.execute(
        text("""
        SELECT rr.metric_id, rr.level, rr.basis, rr."window",
               CASE WHEN r.level = 'state' THEN 'US'
                    ELSE coalesce(r.state_code, '') END AS state_code,
               rr.region_id,
               CASE WHEN m.direction='lower_is_better'
                    THEN rr.value ELSE -rr.value END AS k,
               rr.margin_of_error
        FROM region_rankings rr JOIN metrics m USING (metric_id)
        LEFT JOIN regions r ON r.region_id = rr.region_id
        ORDER BY rr.metric_id,rr.level,rr.basis,rr."window",5
    """)
    )
    updates = []
    # A cohort is one state's places (Milestone 63), or the 50 states (Milestone 72): the
    # key's fifth column is the state, or `US` for states.
    for key, group in groupby(rows, key=lambda row: tuple(row[:5])):
        cohort = list(group)
        counts = significance_counts([(r.k, r.margin_of_error) for r in cohort])
        if counts is not None:
            for row, (better, worse) in zip(cohort, counts, strict=True):
                updates.append((*key[:4], row.region_id, better, worse))
    if not updates:
        return 0
    conn.execute(
        text("""
        CREATE TEMP TABLE rank_range_counts (
          metric_id text, level text, basis text, "window" text, region_id bigint,
          better bigint, worse bigint
        ) ON COMMIT DROP
    """)
    )
    # COPY keeps transport linear and bounded, instead of one UPDATE round-trip per
    # region. All writes stay in rebuild's existing transaction.
    driver = conn.connection.driver_connection
    assert driver is not None
    with (
        driver.cursor() as cursor,
        cursor.copy("COPY rank_range_counts FROM STDIN") as copy,
    ):
        for update in updates:
            copy.write_row(update)
    return int(
        conn.execute(
            text("""
        UPDATE region_rankings rr
        SET rank_best=1+c.better, rank_worst=rr."of"-c.worse
        FROM rank_range_counts c
        WHERE rr.metric_id=c.metric_id AND rr.level=c.level AND rr.basis=c.basis
          AND rr."window"=c."window" AND rr.region_id=c.region_id
    """)
        ).rowcount
    )
