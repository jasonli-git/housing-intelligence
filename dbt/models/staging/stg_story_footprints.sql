-- How big buildings are, town by town (the visual stories, 2026-10-23):
-- Microsoft's outlines, each placed in the town holding its centre. Houses are taken to
-- be the outlines between 400 and 6,000 square feet standing in a town's residential
-- land — sheds and garages fall below, warehouses and schools above — so the median is
-- of buildings the size of homes, not of homes known to be homes. Built once
-- `hip.sources.buildings` has landed. One file per state since Milestone 69
-- (`buildings`, `buildings_pa`); a state's towns are read once its file has landed,
-- and a file's buildings count only in its own state's towns: Microsoft's Pennsylvania
-- file reaches across the Delaware, and moved 38 New Jersey medians before this rule.
{{ config(materialized='table', enabled=var('story_footprints_landed', false)) }}

with building_files as (
    select *, {{ layer_fips('buildings', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/msft_buildings/v2/buildings*.parquet',
                      filename=true)
),
towns as (
    select GEOID as geoid, STATEFP as fips, ST_GeomFromWKB(geom_wkb) as geom
    from read_parquet('{{ var("parquet_dir") }}/census_tiger/*/cousub_*.parquet')
    where COUSUBFP <> '00000'
      and STATEFP in (select distinct fips from building_files where fips is not null)
),
buildings as (
    select fips, ST_Point(lon, lat) as point, sqft
    from building_files
    where fips is not null and sqft between 400 and 6000
),
-- Placed one state at a time, each file's points against its own state's places. A
-- same-state test inside one join becomes a hash join on the state, which then tests
-- every point against every town in it: 81 minutes rather than 17 seconds (2026-12-13).
placed as (
{%- for pair in var('state_fips_pairs') %}
    select t.geoid, b.sqft
    from (select * from buildings where fips = '{{ pair[1] }}') b
    join (select * from towns where fips = '{{ pair[1] }}') t on ST_Contains(t.geom, b.point)
    {{ "union all" if not loop.last }}
{%- endfor %}
),
year as (select {{ var('read_years')['msft_buildings'] }} as y)
select 'msft_buildings' as source_id, 'msft_median_footprint_sqft' as metric_id, geoid,
       'municipality' as level, make_date(y, 1, 1) as period_start,
       make_date(y, 12, 31) as period_end, median(sqft) as value,
       'point_in_polygon' as match_method,
       {{ scoped_layer('buildings', 'left(geoid, 2)') }} as release_layer,
       'v2' as release_vintage
from placed, year group by geoid, y
