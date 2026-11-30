-- The leaderboard needs a 2000 baseline. If upstream drops early years, the ranking
-- would quietly cover far fewer countries. 79 countries were ranked in Nov 2026.
select max(countries_ranked) as countries_ranked
from {{ ref('mart_decarbonization_leaderboard') }}
having coalesce(max(countries_ranked), 0) < {{ var('min_countries_ranked', 60) }}
