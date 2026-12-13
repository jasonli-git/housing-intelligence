-- Transportation noise where homes are (the visual stories, 2026-10-22),
-- from BTS's National Transportation Noise Map, 2022/2023, downloaded by hand and cut to
-- the imagery grid at acquisition (`hip.sources.manual_rasters`): the shares of homes
-- where the modelled 24-hour level is 55 and 65 dB(A) or more. Built once the file has
-- landed (`story_noise_landed`).
-- Aviation and rail 2022, road 2023: dated by its newest part.
-- Each scoped state's blocks sample their own state's image (Milestone 69: one layer per
-- state, `noise` for New Jersey, `noise_pa` for Pennsylvania), and each state's row
-- is its own blocks' alone, so New Jersey's figure holds no Pennsylvania home (#532).
-- A ZIP code crossing a state line pools both states' blocks and cites the lower FIPS's
-- release.
{{ config(materialized='table', enabled=var('story_noise_landed', false)) }}

with raster_file as (
    select *, regexp_extract(filename, 'bts_noise/([^/]+)/', 1) as vintage,
           {{ layer_fips('noise', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/bts_noise/*/noise*.parquet', filename=true)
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
           v.value as db
    from located l left join raster v using (fips, col, row)
),
places as (
    select fips, municipality_geoid as geoid, 'municipality' as level, homes, db from sampled
    union all select fips, county_geoid, 'county', homes, db from sampled
    union all select fips, zcta_geoid, 'zip', homes, db from sampled
    union all select fips, fips, 'state', homes, db from sampled
),
summed as (
    select geoid, level, min(fips) as fips,
           sum(homes) filter (where db >= 55) / nullif(sum(homes) filter (where db is not null), 0) as loud,
           sum(homes) filter (where db >= 65) / nullif(sum(homes) filter (where db is not null), 0) as louder
    from places where geoid is not null group by 1, 2
)
select 'bts_noise' as source_id, metric_id, s.geoid, s.level,
       make_date(2023, 1, 1) as period_start, make_date(2023, 12, 31) as period_end,
       coalesce(value, 0) as value, 'block_pixel' as match_method,
       {{ scoped_layer('noise', 's.fips') }} as release_layer, '2023' as release_vintage
from summed s,
     lateral (values ('noise_homes_share_55db', s.loud),
                     ('noise_homes_share_65db', s.louder)) as v(metric_id, value)
