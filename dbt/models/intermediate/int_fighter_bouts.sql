with completed_fights as (
    select
        f.fight_id,
        f.event_id,
        e.event_date,
        f.weight_class_pt,
        f.is_title_bout,
        f.winner_id,
        f.is_draw,
        f.is_no_contest,
        f.method_group,
        f.finish_round,
        f.total_fight_time_sec,
        f.fighter_a_id,
        f.fighter_b_id
    from {{ ref('stg_espn__fights') }} f
    inner join {{ ref('stg_espn__events') }} e
        on f.event_id = e.event_id
    where f.status = 'completed'
),

unpivoted as (
    select
        fight_id,
        event_id,
        event_date,
        weight_class_pt,
        is_title_bout,
        fighter_a_id as fighter_id,
        fighter_b_id as opponent_id,
        winner_id,
        is_draw,
        is_no_contest,
        method_group,
        finish_round,
        total_fight_time_sec
    from completed_fights

    union all

    select
        fight_id,
        event_id,
        event_date,
        weight_class_pt,
        is_title_bout,
        fighter_b_id as fighter_id,
        fighter_a_id as opponent_id,
        winner_id,
        is_draw,
        is_no_contest,
        method_group,
        finish_round,
        total_fight_time_sec
    from completed_fights
),

enriched as (
    select
        u.fight_id,
        u.event_id,
        u.event_date,
        u.weight_class_pt,
        u.is_title_bout,
        u.fighter_id,
        u.opponent_id,
        (u.winner_id = u.fighter_id) as is_win,
        (u.winner_id is not null and u.winner_id <> u.fighter_id) as is_loss,
        u.is_draw,
        u.is_no_contest,
        case
            when u.winner_id = u.fighter_id then 'W'
            when u.winner_id is not null then 'L'
            when u.is_draw then 'D'
            else 'NC'
        end as outcome_code,
        u.method_group,
        u.finish_round,
        u.total_fight_time_sec,
        -- Atributos físicos na data da luta
        case
            when u.event_date is not null and ft.birth_date is not null then
                round(((u.event_date - ft.birth_date) / 365.25)::numeric, 1)
            else null
        end as fighter_age_at_fight,
        ft.height_cm as fighter_height_cm,
        ft.reach_cm as fighter_reach_cm,
        opp.reach_cm as opponent_reach_cm,
        case
            when ft.reach_cm is not null and opp.reach_cm is not null then
                round((ft.reach_cm - opp.reach_cm)::numeric, 1)
            else null
        end as reach_diff_cm,
        -- Estatísticas ofensivas do lutador
        coalesce(fs.knockdowns, 0) as knockdowns,
        coalesce(fs.sig_str_landed, 0) as sig_str_landed,
        coalesce(fs.sig_str_attempted, 0) as sig_str_attempted,
        coalesce(fs.total_str_landed, 0) as total_str_landed,
        coalesce(fs.total_str_attempted, 0) as total_str_attempted,
        coalesce(fs.td_landed, 0) as td_landed,
        coalesce(fs.td_attempted, 0) as td_attempted,
        coalesce(fs.sub_attempts, 0) as sub_attempts,
        coalesce(fs.advances, 0) as advances,
        coalesce(fs.ctrl_time_sec, 0) as ctrl_time_sec,
        (fs.fight_id is not null) as has_fight_stats,
        -- Estatísticas do oponente (base para métricas de defesa)
        coalesce(ofs.sig_str_landed, 0) as opp_sig_str_landed,
        coalesce(ofs.sig_str_attempted, 0) as opp_sig_str_attempted,
        coalesce(ofs.td_landed, 0) as opp_td_landed,
        coalesce(ofs.td_attempted, 0) as opp_td_attempted,
        row_number() over (
            partition by u.fighter_id
            order by u.event_date desc nulls last, u.fight_id desc
        ) as recency_rank
    from unpivoted u
    left join {{ ref('stg_espn__fighters') }} ft
        on u.fighter_id = ft.fighter_id
    left join {{ ref('stg_espn__fighters') }} opp
        on u.opponent_id = opp.fighter_id
    left join {{ ref('stg_espn__fight_stats') }} fs
        on u.fight_id = fs.fight_id
        and u.fighter_id = fs.fighter_id
    left join {{ ref('stg_espn__fight_stats') }} ofs
        on u.fight_id = ofs.fight_id
        and u.opponent_id = ofs.fighter_id
)

select *
from enriched
