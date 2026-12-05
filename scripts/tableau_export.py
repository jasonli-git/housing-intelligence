"""Prototype: the Tableau feed for "What New Jersey homes actually sell for".

Writes CSVs and a GeoJSON to `data/tableau/` (gitignored), ready to open in Tableau
Public Desktop. A prototype on `experiment/tableau-prototype`, not part of the pipeline:
it reads the warehouse and the SR1A parquet directly and is run by hand.

    uv run python scripts/tableau_export.py

Files
-----
town_month.csv   One row per place (municipality, county, state) per month: a rolling
                 12-month window of usable class-2 SR1A deeds ending that month.
town_year.csv    One row per place per year: tax rate, new and demolished homes.
towns.csv        One row per municipality: name, county, population, tax bill.
nj_towns.geojson Municipal boundaries, simplified, keyed by `geoid`.
CREDITS.txt      The notices the sources' terms ask for.

Only sources whose licence class allows redistribution are read; the script refuses to
run if one of them is reclassified (Tableau Public makes every workbook's data public).
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "tableau"
WAREHOUSE = ROOT / "data" / "duckdb" / "hip.duckdb"
SR1A = ROOT / "data" / "parquet" / "nj_sr1a" / "*" / "sales.parquet"
# A YYMMDD date with a real month and day.
YYMMDD = "^[0-5][0-9](0[1-9]|1[0-2])(0[1-9]|[12][0-9]|3[01])$"

# The classes a public, downloadable copy may carry. non_commercial (Zillow) and
# display_only (Freddie Mac) may be shown on the site but not handed out.
REDISTRIBUTABLE = {"public_domain", "public_record", "attribution"}
SOURCES = {
    "nj_sr1a": "sale prices",
    "nj_modiv": "tax bills",
    "nj_tax_rates": "effective tax rates",
    "nj_construction": "new and demolished homes",
    "census_pep": "population",
    "nj_revaluations": "revaluation years",
}
# A 12-month median from fewer sales than this is shown as blank, not as a figure.
MIN_SALES = 20


def check_licences() -> list[str]:
    registry = yaml.safe_load((ROOT / "config" / "sources.yml").read_text())["sources"]
    notices, refused = [], []
    for source_id in SOURCES:
        entry = registry[source_id]
        if entry.get("licence_class") not in REDISTRIBUTABLE:
            refused.append(f"{source_id} ({entry.get('licence_class')})")
        notices.append(
            f"{entry['name']} — {entry['publisher']}. {entry.get('license', '')}"
        )
        notices.extend(entry.get("notices") or [])
    if refused:
        sys.exit(f"Refusing to export sources not cleared for redistribution: {refused}")
    return notices


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    notices = check_licences()
    con = duckdb.connect()
    con.execute(f"attach '{WAREHOUSE}' as wh (read_only)")
    con.execute("load spatial")

    # Usable (`un_type = 'U'`) one-to-four-family (class 2) deeds, the same filter as
    # `stg_nj_sr1a`. Two differences: a deed is counted once even when two archives carry
    # it (`2026` and `2026ytd` are both the fiscal year to June 2026), and every deed is
    # kept, not only those a three-year window closes on.
    con.execute(f"""
        create temp table deeds as
        with raw as (
            select distinct
                lpad(county_code, 2, '0') || lpad(district_code, 2, '0') as cd_code,
                '34' || lpad((2 * county_code::int - 1)::varchar, 3, '0') as county_geoid,
                serial_number, deed_date,
                verified_sales_price::bigint as price,
                case when try_cast(living_space as int) > 0
                     then try_cast(living_space as int) end as living_area,
                case when try_cast(sales_ratio as double) > 0
                     then try_cast(sales_ratio as double) / 10000 end as sales_ratio,
                make_date(2000 + substr(deed_date, 1, 2)::int,
                          substr(deed_date, 3, 2)::int,
                          substr(deed_date, 5, 2)::int) as deed_on,
                make_date(2000 + substr(date_recorded, 1, 2)::int,
                          substr(date_recorded, 3, 2)::int,
                          substr(date_recorded, 5, 2)::int) as recorded_on
            from read_parquet('{SR1A}')
            where un_type = 'U' and property_class = '2'
              and regexp_matches(verified_sales_price, '^[0-9]+$')
              and verified_sales_price::bigint > 0
              and regexp_matches(deed_date, '{YYMMDD}')
              and regexp_matches(date_recorded, '{YYMMDD}')
        )
        select r.*, m.geoid as town_geoid
        from raw r
        left join wh.main_staging.stg_nj_municipal_codes m on m.identifier = r.cd_code
        where r.deed_on <= r.recorded_on
    """)

    # The window of months the deeds cover fairly. The oldest archive starts with deeds
    # recorded July 2019, so a sale signed earlier is only there if it was recorded late:
    # the first 12-month window that is complete ends June 2020. The newest deeds lag
    # their signing by weeks, so the last full month before the newest recording is the
    # last month shown, and the months before it are still filling in.
    first_month, last_month = con.execute("""
        select date '2020-06-01',
               date_trunc('month', max(recorded_on)) - interval 2 month
        from deeds
    """).fetchone()
    print(f"months {first_month:%Y-%m} to {last_month:%Y-%m}")

    con.execute(f"""
        create temp table town_month as
        with months as (
            select unnest(generate_series(date '{first_month}', date '{last_month}',
                                          interval 1 month))::date as month
        ), levelled as (
            select town_geoid as geoid, 'municipality' as level, * exclude (town_geoid)
            from deeds where town_geoid is not null
            union all select county_geoid, 'county', * exclude (town_geoid) from deeds
            union all select '34', 'state', * exclude (town_geoid) from deeds
        ), windowed as (
            select m.month, l.*
            from months m
            join levelled l
              on l.deed_on >= m.month - interval 11 month
             and l.deed_on < m.month + interval 1 month
        )
        select geoid, level, month,
               count(*) as sales_12m,
               count(*) filter (where date_trunc('month', deed_on) = month)
                   as sales_month,
               case when count(*) >= {MIN_SALES} then median(price) end as median_price,
               case when count(*) >= {MIN_SALES} then quantile_disc(price, 0.25) end
                   as price_q1,
               case when count(*) >= {MIN_SALES} then quantile_disc(price, 0.75) end
                   as price_q3,
               case when count(living_area) >= {MIN_SALES}
                    then round(median(price::double / living_area)) end as price_per_sqft,
               case when count(sales_ratio) >= {MIN_SALES}
                    then round(median(sales_ratio), 4) end as sales_ratio,
               month > date '{last_month}' - interval 3 month as still_filling
        from windowed
        group by geoid, level, month
    """)

    con.execute("""
        create temp table places as
        select r.geoid, r.level, r.name, r.name_lsad,
               case r.level when 'municipality' then c.name
                            when 'county' then r.name end as county
        from wh.main.stg_regions r
        left join wh.main.stg_regions c on c.geoid = r.parent_geoid and c.level = 'county'
        where r.state_code = 'NJ' and r.level in ('state', 'county', 'municipality')
    """)

    con.execute(f"""
        copy (
            select 'NJ' || t.geoid as town_key, p.name as place, p.county, t.*
            from town_month t join places p using (geoid, level)
            order by level, place, month
        ) to '{OUT / "town_month.csv"}' (header)
    """)

    con.execute(f"""
        copy (
            with obs as (
                select geoid, level, year(period_end) as year, metric_id, value
                from wh.main.stg_metric_observation
                where geoid like '34%'
                  and level in ('state', 'county', 'municipality')
                  and metric_id in ('nj_effective_tax_rate', 'nj_units_certified',
                                    'nj_units_demolished', 'nj_net_units_added',
                                    'pep_population')
            )
            select 'NJ' || o.geoid as town_key, p.name as place, p.county,
                   o.geoid, o.level, o.year,
                   max(value) filter (where metric_id = 'nj_effective_tax_rate')
                       as effective_tax_rate,
                   max(value) filter (where metric_id = 'nj_units_certified')
                       as homes_completed,
                   max(value) filter (where metric_id = 'nj_units_demolished')
                       as homes_demolished,
                   max(value) filter (where metric_id = 'nj_net_units_added')
                       as net_homes_added,
                   max(value) filter (where metric_id = 'pep_population') as population
            from obs o join places p using (geoid, level)
            where o.year >= 2014
            group by all
            order by level, place, year
        ) to '{OUT / "town_year.csv"}' (header)
    """)

    con.execute(f"""
        copy (
            with latest as (
                select geoid, metric_id, arg_max(value, period_end) as value
                from wh.main.stg_metric_observation
                where geoid like '34%' and level = 'municipality'
                  and metric_id in ('pep_population', 'modiv_median_tax_bill',
                                    'nj_effective_tax_rate', 'nj_revaluation_year')
                group by all
            )
            select 'NJ' || p.geoid as town_key, p.geoid, p.name as place,
                   p.name_lsad, p.county,
                   max(value) filter (where metric_id = 'pep_population') as population,
                   max(value) filter (where metric_id = 'modiv_median_tax_bill')
                       as median_tax_bill_2024,
                   max(value) filter (where metric_id = 'nj_effective_tax_rate')
                       as effective_tax_rate_2025,
                   -- The latest tax year a revaluation or reassessment took effect. The
                   -- state's lists start in 2017, so a blank means before 2017.
                   max(value) filter (where metric_id = 'nj_revaluation_year')
                       as last_revaluation
            from places p left join latest l using (geoid)
            where p.level = 'municipality'
            group by all
            order by place
        ) to '{OUT / "towns.csv"}' (header)
    """)

    geojson = OUT / "nj_towns.geojson"
    geojson.unlink(missing_ok=True)
    con.execute(f"""
        copy (
            select 'NJ' || r.geoid as town_key, r.name as place,
                   st_simplifypreservetopology(st_geomfromwkb(r.geom_wkb), 0.0003) as geom
            from wh.main.stg_regions r
            where r.state_code = 'NJ' and r.level = 'municipality'
        ) to '{geojson}' with (format gdal, driver 'GeoJSON')
    """)

    (OUT / "CREDITS.txt").write_text(
        "Sources (all cleared for redistribution in config/sources.yml):\n\n"
        + "\n".join(f"- {n}" for n in notices)
        + "\n"
    )

    for name in ("town_month.csv", "town_year.csv", "towns.csv", "nj_towns.geojson"):
        size = (OUT / name).stat().st_size / 1e6
        print(f"{name}: {size:.1f} MB")


if __name__ == "__main__":
    main()
