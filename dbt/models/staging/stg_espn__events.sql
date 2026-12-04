with source as (
    select *
    from {{ source('espn', 'espn_events') }}
),

cleaned as (
    select
        event_id,
        event_url,
        trim(name) as event_name,
        nullif(trim(short_name), '') as short_name,
        season_year,
        case
            when event_date_raw is not null and trim(event_date_raw) <> '' then
                (event_date_raw)::timestamptz
            else null
        end as event_at,
        case
            when event_date_raw is not null and trim(event_date_raw) <> '' then
                ((event_date_raw)::timestamptz at time zone 'UTC')::date
            else null
        end as event_date,
        nullif(trim(venue_name), '') as venue_name,
        nullif(trim(city), '') as city,
        nullif(trim(state), '') as state,
        nullif(trim(country), '') as country,
        status,
        scraped_at
    from source
)

select *
from cleaned
