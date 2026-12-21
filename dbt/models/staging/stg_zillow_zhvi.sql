-- Zillow Home Value Index, long form: in-scope states' places, and all 50 states.
{{ config(materialized='table') }}

{{ zillow_observations('zillow_zhvi', state=true) }}
