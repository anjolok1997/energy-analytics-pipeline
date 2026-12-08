-- Q3: how carbon-intensive is each country's power, and how fast is it improving?
-- Ember lifecycle intensity (gCO₂e/kWh) and power-sector emissions (MtCO₂e), trends over
-- 2010 -> latest Ember year and the 2015 option.
-- Ranked: universe countries generating >= min_generation_twh in their LATEST AVAILABLE
-- year (not a fixed year: many countries have no figure for the newest year yet), with
-- intensity data in >= min_coverage of the window's years. Smaller grids stay in the
-- table as "not ranked" with the reason.

{% set b = var('flat_band') %}

with power_end as (
    select max(window_end) as window_end
    from {{ ref('int_trend_windows') }} where metric = 'power_intensity'
),

windows as (
    select window_start, window_end
    from {{ ref('int_trend_windows') }}
    where metric = 'power_intensity' and window_end = (select window_end from power_end)
),

latest_gen as (
    select iso_code, year as latest_generation_year, generation_twh as latest_generation_twh,
           intensity_gco2e_per_kwh as latest_intensity, clean_share_pct as latest_clean_share_pct,
           fossil_share_pct as latest_fossil_share_pct, emissions_mtco2e as latest_emissions_mt
    from (
        select s.*, row_number() over (partition by iso_code order by year desc) as rn
        from {{ ref('stg_ember') }} s
        where generation_twh is not null
    ) x
    where rn = 1
),

base as (
    select
        c.iso_code, c.country, c.region, c.income_group,
        w.window_start, w.window_end,
        g.latest_generation_year, g.latest_generation_twh, g.latest_intensity,
        g.latest_clean_share_pct, g.latest_fossil_share_pct, g.latest_emissions_mt,
        ci.trend_pct_yr  as intensity_trend_pct_yr,
        ci.trend_ci_low  as intensity_trend_ci_low,
        ci.trend_ci_high as intensity_trend_ci_high,
        ci.coverage      as intensity_coverage,
        em.trend_pct_yr  as emissions_trend_pct_yr,
        em.trend_ci_low  as emissions_trend_ci_low,
        em.trend_ci_high as emissions_trend_ci_high
    from {{ ref('int_country_conformed') }} c
    cross join windows w
    left join latest_gen g on g.iso_code = c.iso_code
    left join {{ ref('int_trends') }} ci
      on ci.iso_code = c.iso_code and ci.metric = 'power_intensity'
     and ci.window_start = w.window_start and ci.window_end = w.window_end
    left join {{ ref('int_trends') }} em
      on em.iso_code = c.iso_code and em.metric = 'power_emissions'
     and em.window_start = w.window_start and em.window_end = w.window_end
    where c.in_universe
),

flagged as (
    select
        base.*,
        case
            when latest_generation_twh is null then 'no Ember power data'
            when latest_generation_twh < {{ var('min_generation_twh') }}
                then 'generates less than {{ var("min_generation_twh") }} TWh'
            when coalesce(intensity_coverage, 0) < {{ var('min_coverage') }}
                then 'intensity missing for more than 20% of the years'
        end                                                                       as not_ranked_reason,
        coalesce(latest_clean_share_pct, 0) >= {{ var('clean_grid_pct') }}       as nearly_all_clean,
        -- F6 pattern: cleaner per kWh but more power-sector emissions. Grids that are already
        -- (nearly) all clean are left out: Ember's lifecycle emissions include building and
        -- running hydro and nuclear plants, so their "rising emissions" are not fossil power.
        intensity_trend_pct_yr < -{{ b }} and emissions_trend_pct_yr > {{ b }}
          and coalesce(latest_clean_share_pct, 0) < {{ var('clean_grid_pct') }}  as cleaner_but_rising,
        intensity_trend_ci_high < 0 and emissions_trend_ci_low > 0                as both_trends_clear,
        -- within boundary_margin of the ±flat_band cut-off: a small revision could flip it
        abs(intensity_trend_pct_yr + {{ b }}) <= {{ var('boundary_margin') }}
          or abs(emissions_trend_pct_yr - {{ b }}) <= {{ var('boundary_margin') }}  as near_cutoff
    from base
)

select
    f.iso_code || '-' || cast(f.window_start as varchar) || '-' || cast(f.window_end as varchar) as power_key,
    f.*,
    f.not_ranked_reason is null                                                   as ranked,
    case when f.not_ranked_reason is null
         then rank() over (partition by f.window_start, f.not_ranked_reason is null order by f.latest_intensity) end
                                                                                  as rank_lowest_intensity,
    case when f.not_ranked_reason is null
         then rank() over (partition by f.window_start, f.not_ranked_reason is null order by f.intensity_trend_pct_yr) end
                                                                                  as rank_fastest_improving,
    -- Named in F6 only if clear in both the 2010 and 2015 windows
    -- and not within 0.1 %/yr of the ±0.5 %/yr cut-off (robustness rule).
    coalesce(f.cleaner_but_rising and f.both_trends_clear and not f.near_cutoff
             and s.cleaner_but_rising and s.both_trends_clear, false)             as f6_nameable
from flagged f
left join flagged s
  on s.iso_code = f.iso_code and s.window_end = f.window_end
 and s.window_start = {{ var('sensitivity_start') }}
