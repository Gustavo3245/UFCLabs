with source as (
    select *
    from {{ source('espn', 'espn_fight_stats') }}
)

select
    fight_id,
    fighter_id,
    coalesce(knockdowns, 0) as knockdowns,
    coalesce(total_str_landed, 0) as total_str_landed,
    coalesce(total_str_attempted, 0) as total_str_attempted,
    coalesce(sig_str_landed, 0) as sig_str_landed,
    coalesce(sig_str_attempted, 0) as sig_str_attempted,
    -- Agregados por alvo (cabeça / corpo / pernas)
    coalesce(dist_head_landed, 0)
        + coalesce(clinch_head_landed, 0)
        + coalesce(ground_head_landed, 0) as head_str_landed,
    coalesce(dist_head_attempted, 0)
        + coalesce(clinch_head_attempted, 0)
        + coalesce(ground_head_attempted, 0) as head_str_attempted,
    coalesce(dist_body_landed, 0)
        + coalesce(clinch_body_landed, 0)
        + coalesce(ground_body_landed, 0) as body_str_landed,
    coalesce(dist_body_attempted, 0)
        + coalesce(clinch_body_attempted, 0)
        + coalesce(ground_body_attempted, 0) as body_str_attempted,
    coalesce(dist_leg_landed, 0)
        + coalesce(clinch_leg_landed, 0)
        + coalesce(ground_leg_landed, 0) as leg_str_landed,
    coalesce(dist_leg_attempted, 0)
        + coalesce(clinch_leg_attempted, 0)
        + coalesce(ground_leg_attempted, 0) as leg_str_attempted,
    -- Agregados por posição (distância / clinch / solo)
    coalesce(dist_head_landed, 0)
        + coalesce(dist_body_landed, 0)
        + coalesce(dist_leg_landed, 0) as dist_str_landed,
    coalesce(dist_head_attempted, 0)
        + coalesce(dist_body_attempted, 0)
        + coalesce(dist_leg_attempted, 0) as dist_str_attempted,
    coalesce(clinch_head_landed, 0)
        + coalesce(clinch_body_landed, 0)
        + coalesce(clinch_leg_landed, 0) as clinch_str_landed,
    coalesce(clinch_head_attempted, 0)
        + coalesce(clinch_body_attempted, 0)
        + coalesce(clinch_leg_attempted, 0) as clinch_str_attempted,
    coalesce(ground_head_landed, 0)
        + coalesce(ground_body_landed, 0)
        + coalesce(ground_leg_landed, 0) as ground_str_landed,
    coalesce(ground_head_attempted, 0)
        + coalesce(ground_body_attempted, 0)
        + coalesce(ground_leg_attempted, 0) as ground_str_attempted,
    -- Quedas, grappling e controle
    coalesce(td_landed, 0) as td_landed,
    coalesce(td_attempted, 0) as td_attempted,
    coalesce(td_slams, 0) as td_slams,
    coalesce(sub_attempts, 0) as sub_attempts,
    coalesce(reversals, 0) as reversals,
    coalesce(advances, 0) as advances,
    coalesce(advance_half_guard, 0) as advance_half_guard,
    coalesce(advance_side, 0) as advance_side,
    coalesce(advance_mount, 0) as advance_mount,
    coalesce(advance_back, 0) as advance_back,
    coalesce(ctrl_time_sec, 0) as ctrl_time_sec,
    scraped_at
from source
