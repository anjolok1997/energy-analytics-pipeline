{# OWID gives Kosovo no ISO code. Map it to the code the World Bank uses (XKX), so it
   isn't dropped as if it were a regional aggregate. #}
{% macro owid_iso(country_col, iso_col) -%}
    coalesce({{ iso_col }}, case when {{ country_col }} = 'Kosovo' then 'XKX' end)
{%- endmacro %}

{# Median across DuckDB and Postgres. #}
{% macro median(expr) -%}
    {{ return(adapter.dispatch('median')(expr)) }}
{%- endmacro %}
{% macro default__median(expr) -%}
    percentile_cont(0.5) within group (order by {{ expr }})
{%- endmacro %}
{% macro duckdb__median(expr) -%}
    median({{ expr }})
{%- endmacro %}

{# Decoupling class (1-6) from GDP trend g and CO2 trend c, both in %/yr.
   Band b (default 0.5 %/yr) is the "flat" band. Class 7 (n/a) is decided before this. #}
{% macro decoupling_class(g, c) -%}
    {%- set b = var('flat_band') -%}
    case
        when {{ g }} > {{ b }} and {{ c }} < -{{ b }} then 1
        when {{ g }} > {{ b }} and abs({{ c }}) <= {{ b }} then 2
        when {{ g }} > {{ b }} and {{ c }} > {{ b }} and {{ c }} < {{ g }} then 3
        when {{ g }} > {{ b }} and {{ c }} >= {{ g }} then 4
        when {{ g }} <= {{ b }} and {{ c }} < -{{ b }} then 5
        when {{ g }} <= {{ b }} and {{ c }} >= -{{ b }} then 6
    end
{%- endmacro %}

{% macro decoupling_class_name(class_id) -%}
    case {{ class_id }}
        when 1 then 'Absolute decoupling'
        when 2 then 'Flat emissions'
        when 3 then 'Relative decoupling'
        when 4 then 'Coupled'
        when 5 then 'Emissions falling, economy flat or shrinking'
        when 6 then 'Emissions flat or rising, economy flat or shrinking'
        when 7 then 'n/a'
    end
{%- endmacro %}
