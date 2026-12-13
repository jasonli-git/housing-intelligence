-- How paved the ground is where homes are (the visual stories, 2026-10-23): NLCD's
-- impervious share, averaged onto the imagery grid at acquisition (`hip.sources.nlcd`),
-- sampled at each 2020 census block's interior point and weighted by its homes, as the
-- canopy is (`stg_story_raster`). Built once it has landed.
-- Each scoped state's blocks sample their own state's image (Milestone 69: one layer per
-- state, `impervious` for New Jersey, `impervious_pa` for Pennsylvania), and each state's row
-- is its own blocks' alone, so New Jersey's figure holds no Pennsylvania home (#532).
-- A ZIP code crossing a state line pools both states' blocks and cites the lower FIPS's
-- release.
{{ config(materialized='table', enabled=var('story_impervious_landed', false)) }}

with raster_file as (
    select *, regexp_extract(filename, 'mrlc_nlcd/([^/]+)/', 1) as vintage,
           {{ layer_fips('impervious', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/mrlc_nlcd/*/impervious*.parquet', filename=true)
),
raster as (
    select fips, col, row, value, xmin, ymax, dx, dy, vintage from raster_file
    where fips is not null
    qualify vintage = max(vintage) over (partition by fips)
),
grid as (
    select fips, any_value(xmin) as xmin, any_value(ymax) as ymax, any_value(dx) as dx,
           any_value(dy) as dy, any_value(vintage) as vintage
    from raster group by fips
),
located as (
    select g.fips, h.municipality_geoid, h.county_geoid, h.zcta_geoid, h.homes,
           floor((ST_X(h.point) - g.xmin) / g.dx)::integer as col,
           floor((g.ymax - ST_Y(h.point)) / g.dy)::integer as row
    from {{ ref('stg_block_homes') }} h join grid g on g.fips = left(h.block_geoid, 2)
),
sampled as (
    select l.fips, l.municipality_geoid, l.county_geoid, l.zcta_geoid, l.homes,
           v.value / 100.0 as paved
    from located l left join raster v using (fips, col, row)
),
places as (
    select fips, municipality_geoid as geoid, 'municipality' as level, homes, paved from sampled
    union all select fips, county_geoid, 'county', homes, paved from sampled
    union all select fips, zcta_geoid, 'zip', homes, paved from sampled
    union all select fips, fips, 'state', homes, paved from sampled
),
summed as (
    select geoid, level, min(fips) as fips,
           sum(homes * paved) filter (where paved is not null)
             / nullif(sum(homes) filter (where paved is not null), 0) as paved
    from places where geoid is not null group by 1, 2
)
select 'mrlc_nlcd' as source_id, 'nlcd_impervious_homes_share' as metric_id, s.geoid,
       s.level, make_date(g.vintage::integer, 1, 1) as period_start,
       make_date(g.vintage::integer, 12, 31) as period_end,
       s.paved as value, 'block_pixel' as match_method,
       {{ scoped_layer('impervious', 's.fips') }} as release_layer,
       g.vintage as release_vintage
from summed s join grid g using (fips) where s.paved is not null
