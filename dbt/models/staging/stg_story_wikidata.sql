-- Each town's incorporation year and the people born in it, as Wikidata records them
-- (the visual stories, 2026-10-23). A municipality is matched by its FIPS 55 code and
-- its county's FIPS code, which together are its GEOID, no names involved. Several
-- items can carry one code (a town and a former one of the same name); the earliest
-- inception among them is kept. Built once `hip.sources.wikidata` has landed.
--
-- One pair of files per state since Milestone 69 (`municipalities`, `births`;
-- `municipalities_pa`, `births_pa`); a state's towns are read once its file has landed.
-- Wikidata writes the code two ways, `42-18672` and `4218672` (about a third of
-- Pennsylvania's townships, 2026-12-13), so both are read.
{{ config(materialized='table', enabled=var('story_wikidata_landed', false)) }}

with town_files as (
    select *, {{ layer_fips('municipalities', 'filename') }} as fips_state
    from read_parquet('{{ var("parquet_dir") }}/wikidata/current/municipalities*.parquet',
                      filename=true, union_by_name=true)
),
towns as (
    select GEOID as geoid
    from read_parquet('{{ var("parquet_dir") }}/census_tiger/*/cousub_*.parquet')
    where COUSUBFP <> '00000'
      and STATEFP in (select distinct fips_state from town_files where fips_state is not null)
),
items as (
    select regexp_extract(item, 'Q[0-9]+$') as qid,
           fips_state || right(county::varchar, 3)
             || regexp_extract(fips::varchar, '^[0-9]{2}-?([0-9]{5})$', 1) as geoid,
           try_cast(left(inception::varchar, 4) as integer) as year
    from town_files
    where fips_state is not null and length(county::varchar) = 5
      and left(county::varchar, 2) = fips_state
      and regexp_matches(fips::varchar, '^' || fips_state || '-?[0-9]{5}$')
),
matched as (select i.* from items i join towns t using (geoid)),
incorporated as (
    select geoid, min(year) as year from matched where year is not null group by 1
),
births as (
    select m.geoid, count(distinct b.person) as people
    from read_parquet('{{ var("parquet_dir") }}/wikidata/current/births*.parquet') b
    join (select distinct qid, geoid from matched) m
      on regexp_extract(b.place, 'Q[0-9]+$') = m.qid
    group by 1
),
year as (select {{ var('read_years')['wikidata'] }} as y)
select 'wikidata' as source_id, 'wikidata_incorporated_year' as metric_id, geoid,
       'municipality' as level, make_date(y, 1, 1) as period_start,
       make_date(y, 12, 31) as period_end, year::double as value,
       'fips' as match_method,
       {{ scoped_layer('municipalities', 'left(geoid, 2)') }} as release_layer,
       'current' as release_vintage
from incorporated, year
union all
select 'wikidata', 'wikidata_notable_births', t.geoid, 'municipality',
       make_date(y, 1, 1), make_date(y, 12, 31), coalesce(b.people, 0)::double, 'fips',
       {{ scoped_layer('births', 'left(t.geoid, 2)') }}, 'current'
from towns t left join births b using (geoid), year
