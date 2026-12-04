with brazilian_fighters as (
    select *
    from {{ ref('fighter_profiles') }}
    where is_brazilian
),

upcoming_appearances as (
    select distinct on (fighter_id)
        fighter_id,
        event_id as next_event_id,
        event_name as next_event_name,
        event_date as next_event_date,
        opponent_name as next_opponent_name
    from (
        select
            f.fighter_a_id as fighter_id,
            e.event_id,
            e.event_name,
            e.event_date,
            fb.full_name as opponent_name
        from {{ ref('stg_espn__fights') }} f
        inner join {{ ref('stg_espn__events') }} e
            on f.event_id = e.event_id
        inner join {{ ref('stg_espn__fighters') }} fb
            on f.fighter_b_id = fb.fighter_id
        where f.status = 'upcoming'

        union all

        select
            f.fighter_b_id as fighter_id,
            e.event_id,
            e.event_name,
            e.event_date,
            fa.full_name as opponent_name
        from {{ ref('stg_espn__fights') }} f
        inner join {{ ref('stg_espn__events') }} e
            on f.event_id = e.event_id
        inner join {{ ref('stg_espn__fighters') }} fa
            on f.fighter_a_id = fa.fighter_id
        where f.status = 'upcoming'
    ) all_upcoming
    order by fighter_id, event_date asc nulls last
)

select
    bf.fighter_id,
    bf.full_name,
    bf.nickname,
    bf.primary_weight_class_pt,
    bf.height_cm,
    bf.weight_kg,
    bf.reach_cm,
    bf.stance_pt,
    bf.current_age_years,
    bf.record_raw,
    bf.ufc_fights,
    bf.ufc_wins,
    bf.ufc_losses,
    {{ safe_pct('bf.ufc_wins', 'bf.ufc_fights') }} as ufc_win_rate_pct,
    bf.finish_rate_pct,
    bf.style_archetype,
    bf.current_streak,
    (ua.fighter_id is not null) as is_on_upcoming_card,
    ua.next_event_id,
    ua.next_event_name,
    ua.next_event_date,
    ua.next_opponent_name,
    now() as updated_at
from brazilian_fighters bf
left join upcoming_appearances ua
    on bf.fighter_id = ua.fighter_id
order by is_on_upcoming_card desc, bf.ufc_wins desc, bf.full_name asc
