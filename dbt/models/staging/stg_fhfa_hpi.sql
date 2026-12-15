-- FHFA House Price Index, state level, quarterly — two flavors from the one master file.
--
-- `fhfa_hpi` is purchase-only and seasonally adjusted, from 1991. The all-transactions
-- index (Milestone 21) adds appraisals from refinances and reaches back to 1975, but is
-- published unadjusted only, so the two are separate metrics rather than one series
-- spliced from two methods. It is the series FRED republishes as NJSTHPI; reading it here
-- keeps one source and one release for FHFA's numbers instead of two.
--
-- County annual indexes are staged separately. The monthly national series below
-- stays separate from the state quarterly observations.
{{ config(materialized='table') }}

with flavors as (
    select 'fhfa_hpi' as metric_id, *, index_sa::double as value
    from read_parquet('{{ var("parquet_dir") }}/fhfa_hpi/current/master.parquet')
    where hpi_flavor = 'purchase-only'
    union all
    select 'fhfa_hpi_all_transactions', *, index_nsa::double
    from read_parquet('{{ var("parquet_dir") }}/fhfa_hpi/current/master.parquet')
    where hpi_flavor = 'all-transactions'
)
select
    'fhfa_hpi' as source_id,
    metric_id,
    -- place_id is the two-letter state code; regions keys states on FIPS.
    -- Every one of the 50 states (Milestone 72): the comparison a covered state's
    -- briefing is set against; the others are regions held for comparison only.
    case place_id {% for s in var("fifty_state_fips_pairs") %}
        when '{{ s[0] }}' then '{{ s[1] }}'{% endfor %}
    end as geoid,
    'state' as level,
    make_date(yr, (period - 1) * 3 + 1, 1) as period_start,
    (make_date(yr, (period - 1) * 3 + 1, 1) + interval 3 month - interval 1 day)::date
        as period_end,
    value,
    'state_code' as match_method,
    -- The combined `hpi_master.csv` is the only release this source has.
    'master' as release_layer,
    'current' as release_vintage
from flavors
where level = 'State'
  -- The statewide index. FHFA also publishes a non-metro index for a state's areas
  -- outside its metros; New Jersey has none, so it went unnoticed until Pennsylvania
  -- (Milestone 63), where it doubled every quarter.
  and hpi_type = 'traditional'
  and frequency = 'quarterly'
  and place_id in ({% for s in var("fifty_state_fips_pairs") %}'{{ s[0] }}'{% if not loop.last %}, {% endif %}{% endfor %})
  and value is not null

union all

-- Monthly national purchase-only series. Do not admit Census divisions (they are the
-- next block, a metric of their own), quarterly
-- observations, unadjusted indexes or refinance-inclusive flavors into this series.
select
    'fhfa_hpi' as source_id,
    'fhfa_hpi_us_monthly' as metric_id,
    'US' as geoid,
    'nation' as level,
    make_date(yr, period, 1) as period_start,
    (make_date(yr, period, 1) + interval 1 month - interval 1 day)::date as period_end,
    index_sa::double as value,
    'national' as match_method,
    'master' as release_layer,
    'current' as release_vintage
from read_parquet('{{ var("parquet_dir") }}/fhfa_hpi/current/master.parquet')
where level = 'USA or Census Division'
  and place_id = 'USA'
  and frequency = 'monthly'
  and hpi_flavor = 'purchase-only'
  and index_sa is not null

union all

-- The same monthly purchase-only index for each of the Census Bureau's nine divisions
-- (Milestone 67), for the home page's region map, against the census-division regions
-- migration 0040 made. A metric of its own rather than `fhfa_hpi_us_monthly`, whose
-- name and description say national. FHFA keys a division by an abbreviation; the
-- GEOID is the Census Bureau's division code.
select
    'fhfa_hpi' as source_id,
    'fhfa_hpi_division_monthly' as metric_id,
    case place_id
        when 'DV_NE' then '1' when 'DV_MA' then '2' when 'DV_ENC' then '3'
        when 'DV_WNC' then '4' when 'DV_SA' then '5' when 'DV_ESC' then '6'
        when 'DV_WSC' then '7' when 'DV_MT' then '8' when 'DV_PAC' then '9'
    end as geoid,
    'census_division' as level,
    make_date(yr, period, 1) as period_start,
    (make_date(yr, period, 1) + interval 1 month - interval 1 day)::date as period_end,
    index_sa::double as value,
    'census_division' as match_method,
    'master' as release_layer,
    'current' as release_vintage
from read_parquet('{{ var("parquet_dir") }}/fhfa_hpi/current/master.parquet')
where level = 'USA or Census Division'
  and place_id in ('DV_NE', 'DV_MA', 'DV_ENC', 'DV_WNC', 'DV_SA', 'DV_ESC', 'DV_WSC', 'DV_MT', 'DV_PAC')
  and frequency = 'monthly'
  and hpi_flavor = 'purchase-only'
  and index_sa is not null
