-- Night-time brightness where homes are (the visual stories, 2026-10-22),
-- from EOG's annual VIIRS night lights, downloaded by hand and cut to the imagery grid
-- at acquisition (`hip.sources.manual_rasters`). Built once the file has landed
-- (`story_lights_landed`), so the pipeline runs before it is handed in.
-- Each scoped state's blocks sample their own state's image (Milestone 69: one layer per
-- state, `lights` for New Jersey, `lights_pa` for Pennsylvania), and each state's row
-- is its own blocks' alone, so New Jersey's figure holds no Pennsylvania home (#532).
-- A ZIP code crossing a state line pools both states' blocks and cites the lower FIPS's
-- release.
{{ config(materialized='table', enabled=var('story_lights_landed', false)) }}

with raster_file as (
    select *, regexp_extract(filename, 'eog_vnl/([^/]+)/', 1) as vintage,
           {{ layer_fips('lights', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/eog_vnl/*/lights*.parquet', filename=true)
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
           v.value as radiance
    from located l left join raster v using (fips, col, row)
),
places as (
    select fips, municipality_geoid as geoid, 'municipality' as level, homes, radiance from sampled
    union all select fips, county_geoid, 'county', homes, radiance from sampled
    union all select fips, zcta_geoid, 'zip', homes, radiance from sampled
    union all select fips, fips, 'state', homes, radiance from sampled
),
summed as (
    select geoid, level, min(fips) as fips,
           sum(homes * radiance) filter (where radiance is not null)
             / nullif(sum(homes) filter (where radiance is not null), 0) as radiance
    from places where geoid is not null group by 1, 2
)
select 'eog_vnl' as source_id, 'lights_homes_radiance' as metric_id, s.geoid, s.level,
       make_date(g.vintage::integer, 1, 1) as period_start,
       make_date(g.vintage::integer, 12, 31) as period_end,
       s.radiance as value, 'block_pixel' as match_method,
       {{ scoped_layer('lights', 's.fips') }} as release_layer, g.vintage as release_vintage
from summed s join grid g using (fips) where s.radiance is not null
