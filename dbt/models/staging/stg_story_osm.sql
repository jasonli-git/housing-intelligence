-- Chains, diners, bagel shops and pizzerias in each town, from OpenStreetMap (the visual
-- stories, 2026-10-22; bagels and pizza 2026-10-23).
--
-- A brand's places counted once each: a Wawa is often mapped twice, the store and its
-- fuel canopy, so a place within 150 metres of another of the same brand with a smaller
-- id is dropped. A diner is a restaurant tagged cuisine=diner or named one. Counted in
-- the municipality, county and ZIP code holding the point; every town gets a row, zero
-- where none is mapped, so a missing count reads as none mapped rather than unknown.
-- © OpenStreetMap contributors, ODbL: these counts are offered under the same licence.
--
-- One extract per state since Milestone 69 (`places`, `places_pa`). Geofabrik's cuts
-- overlap a little at the border, so each file counts only in its own state's towns and
-- counties, and duplicates are merged within a file: each state's figures are worked out
-- as if it were alone (#532). Only states whose extract has landed get rows: a state
-- with no file has no counts, not zeros.
{{ config(materialized='table') }}

with raw_file as (
    select *, {{ layer_fips('places', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/osm_nj/current/places*.parquet',
                      filename=true, union_by_name=true)
),
landed as (select distinct fips from raw_file where fips is not null),
raw as (
    select fips, osm_id, name, brand, amenity, cuisine, ST_Point(lon, lat) as point
    from raw_file where fips is not null
),
labelled as (
    select fips, osm_id, point,
           case
               when brand = 'Wawa' then 'wawa'
               when brand in ('QuickChek', 'Quick Chek') or name ilike 'quick%chek%' then 'quickchek'
               -- Milestone 70: Sheetz by its brand, or an unbranded fuel station named
               -- Sheetz; its car washes are not stores.
               when brand = 'Sheetz' or (brand is null and name = 'Sheetz' and amenity = 'fuel') then 'sheetz'
               when brand = 'Starbucks' then 'starbucks'
               when brand like 'Dunkin%' then 'dunkin'
               when brand = 'Trader Joe''s' then 'trader_joes'
               when brand = 'Whole Foods Market' then 'whole_foods'
               when cuisine ilike '%diner%'
                 or (amenity = 'restaurant' and name ilike '%diner%') then 'diner'
               -- The pizza-bagel line (2026-10-23): a place tagged with the cuisine or
               -- named for it. A pizzeria-and-bagel shop counts once, as a bagel shop.
               when cuisine ilike '%bagel%' or name ilike '%bagel%' then 'bagel'
               when cuisine ilike '%pizza%'
                 or (amenity in ('restaurant', 'fast_food') and name ilike '%pizz%')
                 then 'pizza'
           end as kind
    from raw
),
kept as (
    select l.* from labelled l
    where l.kind is not null
      and not exists (
          select 1 from labelled o
          where o.fips = l.fips and o.kind = l.kind and o.osm_id < l.osm_id
            -- About 150 metres at New Jersey's latitude, in degrees.
            and abs(ST_X(o.point) - ST_X(l.point)) < 0.0018
            and abs(ST_Y(o.point) - ST_Y(l.point)) < 0.00135
      )
),
towns as (
    select GEOID as geoid, STATEFP as fips, ST_GeomFromWKB(geom_wkb) as geom
    from read_parquet('{{ var("parquet_dir") }}/census_tiger/*/cousub_*.parquet')
    where COUSUBFP <> '00000' and STATEFP in (select fips from landed)
),
counties as (
    select GEOID as geoid, STATEFP as fips, ST_GeomFromWKB(geom_wkb) as geom
    from read_parquet('{{ var("parquet_dir") }}/census_tiger/*/county.parquet')
    where STATEFP in (select fips from landed)
),
-- Placed one state at a time, each file's points against its own state's places. A
-- same-state test inside one join becomes a hash join on the state, which then tests
-- every point against every town in it: 81 minutes rather than 17 seconds (2026-12-13).
placed as (
{%- for pair in var('state_fips_pairs') %}
    select k.kind, t.geoid, 'municipality' as level
    from (select * from kept where fips = '{{ pair[1] }}') k
    join (select * from towns where fips = '{{ pair[1] }}') t on ST_Contains(t.geom, k.point)
    union all
    select k.kind, c.geoid, 'county'
    from (select * from kept where fips = '{{ pair[1] }}') k
    join (select * from counties where fips = '{{ pair[1] }}') c
      on ST_Contains(c.geom, k.point)
    union all
    select k.kind, c.fips, 'state'
    from (select * from kept where fips = '{{ pair[1] }}') k
    join (select * from counties where fips = '{{ pair[1] }}') c
      on ST_Contains(c.geom, k.point)
    {{ "union all" if not loop.last }}
{%- endfor %}
),
regions as (
    select geoid, 'municipality' as level from towns
    union all select geoid, 'county' from counties
    union all select fips, 'state' from landed
),
kinds as (
    select * from (values ('wawa'), ('quickchek'), ('sheetz'), ('starbucks'), ('dunkin'),
                          ('trader_joes'), ('whole_foods'), ('diner'), ('bagel'),
                          ('pizza')) as k(kind)
),
counted as (
    select r.geoid, r.level, k.kind,
           (select count(*) from placed p where p.geoid = r.geoid and p.level = r.level
              and p.kind = k.kind) as n
    from regions r, kinds k
),
year as (select {{ var('read_years')['osm_nj'] }} as y)
select 'osm_nj' as source_id, 'osm_' || kind || '_count' as metric_id, geoid, level,
       make_date(y, 1, 1) as period_start, make_date(y, 12, 31) as period_end,
       n::double as value, 'point_in_polygon' as match_method,
       {{ scoped_layer('places', 'left(geoid, 2)') }} as release_layer,
       'current' as release_vintage
from counted, year
