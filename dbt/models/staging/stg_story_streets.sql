-- What towns name their streets (the visual stories, 2026-10-22), from
-- TIGER's road files: the distinct names of local roads (MAF/TIGER class S1400) in each
-- town, a road placed in the town holding the midpoint of its first edge there.
--
-- Two shares of those names: ones ending in Court, Circle, Lane, Way, Place or Terrace,
-- the vocabulary of post-war subdivisions and their dead ends, and ones ending in Street
-- or Avenue, the grid's. A directional after the suffix ("Main St N") is allowed.
--
-- One file per county per state since Milestone 69 (`roads_001`, `roads_001_pa`); a
-- state's towns are read once its road files have landed, and a state's roads are placed
-- only in its own towns.
{{ config(materialized='table') }}

with road_files as (
    select *, {{ layer_fips('roads_[0-9]{3}', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/census_tiger_roads/*/roads_*.parquet',
                      filename=true, union_by_name=true)
),
roads as (
    select fips, FULLNAME as name, ST_GeomFromWKB(geom_wkb) as geom
    from road_files
    where fips is not null and MTFCC = 'S1400' and FULLNAME is not null
),
towns as (
    select GEOID as geoid, STATEFP as fips, ST_GeomFromWKB(geom_wkb) as geom
    from read_parquet('{{ var("parquet_dir") }}/census_tiger/*/cousub_*.parquet')
    where COUSUBFP <> '00000'
      and STATEFP in (select distinct fips from road_files where fips is not null)
),
-- Placed one state at a time, each file's points against its own state's places. A
-- same-state test inside one join becomes a hash join on the state, which then tests
-- every point against every town in it: 81 minutes rather than 17 seconds (2026-12-13).
named as (
{%- for pair in var('state_fips_pairs') %}
    select distinct t.geoid, r.name
    from (select * from roads where fips = '{{ pair[1] }}') r
    join (select * from towns where fips = '{{ pair[1] }}') t
      on ST_Contains(t.geom, ST_PointOnSurface(r.geom))
    {{ "union all" if not loop.last }}
{%- endfor %}
),
summed as (
    select geoid,
           count(*) filter (where regexp_matches(name, ' (Ct|Cir|Ln|Way|Pl|Ter)( [NSEW]{1,2})?$'))
             / count(*) as cul,
           count(*) filter (where regexp_matches(name, ' (St|Ave)( [NSEW]{1,2})?$'))
             / count(*) as grid,
           count(*) as names
    from named group by 1
    having count(*) >= 10
)
select 'census_tiger_roads' as source_id, metric_id, geoid, 'municipality' as level,
       make_date({{ var('tiger_roads_year') }}, 1, 1) as period_start,
       make_date({{ var('tiger_roads_year') }}, 12, 31) as period_end,
       value::double as value, 'point_in_polygon' as match_method,
       -- Each town's names come from its own county's file (`TigerRoadsAdapter`).
       'roads_' || substr(geoid, 3, 3) || case left(geoid, 2)
       {%- for pair in var('state_fips_pairs') %}
           when '{{ pair[1] }}' then '{{ "" if pair[0] == "NJ" else "_" ~ pair[0] | lower }}'
       {%- endfor %}
       end as release_layer,
       '{{ var("tiger_roads_year") }}' as release_vintage
from summed,
     lateral (values ('streets_court_circle_share', cul),
                     ('streets_street_avenue_share', grid)) as v(metric_id, value)
