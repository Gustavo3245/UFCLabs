with source as (
    select *
    from {{ source('espn', 'espn_judge_scorecards') }}
)

select
    fight_id,
    fighter_id,
    official_id,
    nullif(trim(judge_name), '') as judge_name,
    score_order,
    score_value,
    scraped_at
from source
