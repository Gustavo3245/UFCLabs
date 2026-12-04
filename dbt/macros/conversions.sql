{% macro inches_to_cm(column_name) -%}
    case
        when {{ column_name }} is null or {{ column_name }} <= 0 then null
        else round(({{ column_name }})::numeric * 2.54, 1)
    end
{%- endmacro %}


{% macro lbs_to_kg(column_name) -%}
    case
        when {{ column_name }} is null or {{ column_name }} <= 0 then null
        else round(({{ column_name }})::numeric * 0.45359237, 1)
    end
{%- endmacro %}


{% macro mm_ss_to_sec(column_name) -%}
    case
        when {{ column_name }} is null then null
        when trim({{ column_name }}) ~ '^\d+:\d{2}$' then
            (split_part(trim({{ column_name }}), ':', 1)::int * 60)
            + split_part(trim({{ column_name }}), ':', 2)::int
        else null
    end
{%- endmacro %}


{% macro safe_pct(numerator, denominator) -%}
    round(
        ({{ numerator }})::numeric * 100.0
        / nullif(({{ denominator }})::numeric, 0),
        2
    )
{%- endmacro %}


{% macro safe_rate_per_min(numerator, total_seconds) -%}
    round(
        ({{ numerator }})::numeric * 60.0
        / nullif(({{ total_seconds }})::numeric, 0),
        2
    )
{%- endmacro %}


{% macro safe_rate_per_15m(numerator, total_seconds) -%}
    round(
        ({{ numerator }})::numeric * 900.0
        / nullif(({{ total_seconds }})::numeric, 0),
        2
    )
{%- endmacro %}
