-- Chains, diners, bagel shops, pizzerias and the other kinds of place the Starbucks index
-- compares, in each town, from Overture Maps Places (Milestone 60; the index's list
-- widened 2026-11-03): the Starbucks index, the pizza–bagel line and, from 2026-11-03, the
-- Wawa line. Diner capital, which read the diner counts, was taken down 2026-12-20 (#594).
--
-- A chain is matched on Overture's brand, a kind of place on its primary category. Wegmans
-- is mostly listed by name with no brand, so it is matched on either.
-- Overture merges several providers, so a shop can be listed twice: places of one kind
-- within 150 metres of another with a smaller id are dropped, as for OpenStreetMap.
-- Places marked permanently closed are dropped. No confidence floor: with duplicates
-- merged and only points inside New Jersey's towns counted, the statewide counts sat at
-- or below outside store counts at every floor tried (2026-11-03), and a floor only
-- removed real shops. A place whose only provider is All the Places, scraped from chains'
-- own store locators under a licence those sites never granted, is dropped (ARCHITECTURE
-- #271, owner 2026-11-03): about 32 QuickChek, 33 Dunkin' and 9 Wawa stores no other
-- provider lists, so those counts are a floor.
--
-- One file per state since Milestone 69 (`places`, `places_pa`). The boxes overlap at
-- the border (New Jersey's reaches past Philadelphia), so each file counts only in its
-- own state's towns and counties, and duplicates are merged within a file: each state's
-- figures are worked out as if it were alone, and New Jersey's hold no Pennsylvania shop
-- (#532). Only states whose file has landed get rows: a state with no file has no
-- counts, not zeros.
{{ config(materialized='table') }}

with raw_file as (
    select *, {{ layer_fips('places', 'filename') }} as fips
    from read_parquet('{{ var("parquet_dir") }}/overture_places/current/places*.parquet',
                      filename=true, union_by_name=true)
),
landed as (select distinct fips from raw_file where fips is not null),
raw as (
    select fips, id, name, brand, category, ST_Point(lon, lat) as point
    from raw_file
    where fips is not null
      and coalesce(operating_status, 'open') <> 'permanently_closed'
      -- Overture's own labels ride along with every provider's.
      and list_filter(datasets, d -> d not in ('Overture', 'Overture-signals'))
          <> ['AllThePlaces']
),
labelled as (
    select fips, id, point,
           case
               -- A brand match is the chain's own listing when it carries the chain's name
               -- or a street address: Pittsburgh's Coco Wawa Hot Chicken is tagged with
               -- Wawa's brand (Milestone 70).
               when brand = 'Wawa' and (name ilike 'wawa%' or regexp_matches(name, '^[0-9]')) then 'wawa'
               when brand = 'QuickChek' then 'quickchek'
               -- Sheetz, for Pennsylvania's Sheetz–Wawa line (Milestone 70): its brand, or
               -- an unbranded fuel or convenience listing named for it. Its car washes,
               -- offices and the ATMs inside its stores are not stores.
               when brand = 'Sheetz'
                 or (brand is null and name ilike 'sheetz%' and name not ilike '%office%'
                     and category in ('convenience_store', 'gas_station', 'fueling_station')) then 'sheetz'
               when brand = 'Starbucks' then 'starbucks'
               when brand = 'Dunkin''' then 'dunkin'
               when brand = 'Trader Joe''s' then 'trader_joes'
               when brand = 'Whole Foods Market' then 'whole_foods'
               when brand = 'Kings Food Markets' then 'kings'
               when 'Wegmans' in (brand, name) then 'wegmans'
               when brand = 'Playa Bowls' then 'playa_bowls'
               when brand = 'McDonald''s' then 'mcdonalds'
               when brand in ('Dollar General', 'Dollar Tree', 'Family Dollar') then 'dollar_store'
               when category = 'diner' then 'diner'
               when category = 'bagel_shop' then 'bagel'
               when category = 'pizza_restaurant' then 'pizza'
               when category = 'tennis_court' then 'tennis'
               when category = 'yoga_studio' then 'yoga'
               when category = 'golf_course' then 'golf'
               when category = 'laundromat' then 'laundromat'
               when category = 'pawn_shop' then 'pawn'
           end as kind
    from raw
),
kept as (
    select l.* from labelled l
    where l.kind is not null
      and not exists (
          select 1 from labelled o
          where o.fips = l.fips and o.kind = l.kind and o.id < l.id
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
                          ('pizza'), ('kings'), ('wegmans'), ('playa_bowls'),
                          ('mcdonalds'), ('dollar_store'), ('tennis'), ('yoga'), ('golf'),
                          ('laundromat'), ('pawn')) as k(kind)
),
counted as (
    select r.geoid, r.level, k.kind,
           (select count(*) from placed p where p.geoid = r.geoid and p.level = r.level
              and p.kind = k.kind) as n
    from regions r, kinds k
),
year as (select {{ var('read_years')['overture_places'] }} as y)
select 'overture_places' as source_id, 'overture_' || kind || '_count' as metric_id,
       geoid, level, make_date(y, 1, 1) as period_start, make_date(y, 12, 31) as period_end,
       n::double as value, 'point_in_polygon' as match_method,
       {{ scoped_layer('places', 'left(geoid, 2)') }} as release_layer,
       'current' as release_vintage
from counted, year
