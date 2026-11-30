-- Row-count floor: a truncated or half-failed download would silently shrink the
-- dashboard. The full OWID file has about 220 countries; CI's sample file sets
-- min_countries lower with --vars.
{{ config(severity='error') }}

select count(distinct iso_code) as countries
from {{ ref('stg_energy') }}
having count(distinct iso_code) < {{ var('min_countries', 150) }}
