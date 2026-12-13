-- Tree canopy and ground height where homes are (the visual stories,
-- 2026-10-22): each 2020 census block's interior point placed in its ~100 m pixel of
-- the image `hip.sources.imagery` cut, its homes the weight.
--
-- Per municipality, county, ZIP code and the state: the homes-weighted mean canopy
-- (a share, 0 to 1), the homes-weighted mean ground height in feet, and the share of
-- homes standing under 10 feet above sea level. Where people live, not across a town's
-- fields and marsh. A block's homes are all at its interior point, which in a large
-- rural block can be far from some of them.
-- Each scoped state's blocks sample their own state's images (Milestone 69: `canopy`
-- and `elevation` for New Jersey, `canopy_pa` and `elevation_pa` for Pennsylvania), and
-- each state's row is its own blocks' alone, so New Jersey's figure holds no
-- Pennsylvania home (#532). A ZIP code crossing a state line pools both states' blocks
-- and cites the lower FIPS's release.
{{ config(materialized='table') }}

with canopy_file as (
    select *, regexp_extract(filename, 'usfs_tcc/([^/]+)/', 1) as vintage,
           {{ layer_fips('canopy', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/usfs_tcc/*/canopy*.parquet', filename=true)
),
canopy as (
    select fips, col, row, value, xmin, ymax, dx, dy, vintage from canopy_file
    where fips is not null
    qualify vintage = max(vintage) over (partition by fips)
),
elevation as (
    select {{ layer_fips('elevation', 'filename') }} as fips, col, row, value, xmin, ymax, dx, dy
    from read_parquet('{{ var("parquet_dir") }}/usgs_3dep/current/elevation*.parquet', filename=true)
),
grid as (
    select fips, any_value(xmin) as xmin, any_value(ymax) as ymax, any_value(dx) as dx,
           any_value(dy) as dy, any_value(vintage) as vintage
    from canopy group by fips
),
egrid as (
    select fips, any_value(xmin) as xmin, any_value(ymax) as ymax, any_value(dx) as dx,
           any_value(dy) as dy
    from elevation where fips is not null group by fips
),
blocks as (
    select left(h.block_geoid, 2) as fips, h.municipality_geoid, h.county_geoid,
           h.zcta_geoid, h.homes, ST_X(h.point) as lon, ST_Y(h.point) as lat
    from {{ ref('stg_block_homes') }} h
),
-- Each block's pixel in each image, worked out first: the joins below are then plain
-- equality joins, which DuckDB will not do on columns of a cross-joined grid. A state
-- with one image and not the other keeps its blocks, with the missing one empty.
located as (
    select b.*,
           floor((b.lon - g.xmin) / g.dx)::integer as c_col,
           floor((g.ymax - b.lat) / g.dy)::integer as c_row,
           floor((b.lon - eg.xmin) / eg.dx)::integer as e_col,
           floor((eg.ymax - b.lat) / eg.dy)::integer as e_row
    from blocks b
    left join grid g using (fips)
    left join egrid eg using (fips)
    where g.fips is not null or eg.fips is not null
),
sampled as (
    select l.fips, l.municipality_geoid, l.county_geoid, l.zcta_geoid, l.homes,
           c.value / 100.0 as canopy, e.value * 3.28084 as feet
    from located l
    left join canopy c on c.fips = l.fips and c.col = l.c_col and c.row = l.c_row
    left join elevation e on e.fips = l.fips and e.col = l.e_col and e.row = l.e_row
),
places as (
    select fips, municipality_geoid as geoid, 'municipality' as level, homes, canopy, feet from sampled
    union all
    select fips, county_geoid, 'county', homes, canopy, feet from sampled
    union all
    select fips, zcta_geoid, 'zip', homes, canopy, feet from sampled
    union all
    select fips, fips, 'state', homes, canopy, feet from sampled
),
summed as (
    select geoid, level, min(fips) as fips,
           sum(homes * canopy) filter (where canopy is not null)
             / nullif(sum(homes) filter (where canopy is not null), 0) as canopy,
           sum(homes * feet) filter (where feet is not null)
             / nullif(sum(homes) filter (where feet is not null), 0) as feet,
           sum(homes) filter (where feet < 10)
             / nullif(sum(homes) filter (where feet is not null), 0) as low
    from places where geoid is not null group by 1, 2
),
dated as (select {{ var('read_years')['usgs_3dep'] }} as elevation_year)
select * from (
    select 'usfs_tcc' as source_id, 'tree_canopy_homes_share' as metric_id, s.geoid, s.level,
           make_date(g.vintage::integer, 1, 1) as period_start,
           make_date(g.vintage::integer, 12, 31) as period_end,
           s.canopy as value, 'block_pixel' as match_method,
           {{ scoped_layer('canopy', 's.fips') }} as release_layer,
           g.vintage as release_vintage
    from summed s join grid g using (fips) where s.canopy is not null
    union all
    select 'usgs_3dep', metric_id, s.geoid, s.level,
           make_date(elevation_year, 1, 1), make_date(elevation_year, 12, 31),
           value, 'block_pixel', {{ scoped_layer('elevation', 's.fips') }}, 'current'
    from summed s, dated,
         lateral (values ('elevation_homes_feet', s.feet),
                         ('elevation_low_homes_share', coalesce(s.low, 0))) as v(metric_id, value)
    where s.feet is not null
)
