{{ config(
    post_hook=[
        "create index if not exists idx_marts_fighter_profiles_country on {{ this }} (country_code)",
        "create index if not exists idx_marts_fighter_profiles_division on {{ this }} (primary_weight_class_pt)",
        "create index if not exists idx_marts_fighter_profiles_brazilian on {{ this }} (is_brazilian)"
    ]
) }}

with fighters as (
    select *
    from {{ ref('stg_espn__fighters') }}
    where not is_placeholder_fighter
),

metrics as (
    select *
    from {{ ref('int_fighter_metrics') }}
),

base as (
    select
        f.fighter_id,
        f.full_name,
        f.normalized_name,
        f.nickname,
        f.gender,
        f.is_active,
        f.height_cm,
        f.weight_kg,
        f.reach_cm,
        f.stance_pt,
        f.birth_date,
        case
            when f.birth_date is not null then
                round(((current_date - f.birth_date) / 365.25)::numeric, 1)
            else null
        end as current_age_years,
        f.nationality,
        f.country_code,
        f.is_brazilian,
        f.team_name,
        coalesce(m.primary_weight_class_pt, f.default_weight_class_pt) as primary_weight_class_pt,
        f.record_raw,
        f.career_wins,
        f.career_losses,
        f.career_draws,
        coalesce(m.ufc_fights, 0) as ufc_fights,
        coalesce(m.ufc_wins, 0) as ufc_wins,
        coalesce(m.ufc_losses, 0) as ufc_losses,
        coalesce(m.ufc_draws, 0) as ufc_draws,
        coalesce(m.ufc_no_contests, 0) as ufc_no_contests,
        (coalesce(m.ufc_fights, 0) >= 3) as has_sufficient_sample,
        m.last_fight_date,
        m.finish_rate_pct,
        m.ko_win_pct,
        m.sub_win_pct,
        m.dec_win_pct,
        coalesce(m.total_stats_time_sec, 0) as total_stats_time_sec,
        m.sig_str_per_min,
        m.sig_str_absorbed_min,
        m.sig_str_accuracy_pct,
        m.sig_str_defense_pct,
        m.td_avg_15m,
        m.td_accuracy_pct,
        m.td_defense_pct,
        m.sub_avg_15m,
        m.advances_per_15m,
        m.kd_per_15m,
        m.ctrl_time_pct,
        coalesce(m.last3_fights, 0) as last3_fights,
        coalesce(m.last3_wins, 0) as last3_wins,
        m.last3_sig_str_per_min,
        m.last3_td_avg_15m,
        coalesce(m.current_streak, 0) as current_streak
    from fighters f
    left join metrics m
        on f.fighter_id = m.fighter_id
),

radar_ranked as (
    select
        fighter_id,
        round(
            (percent_rank() over (order by coalesce(sig_str_per_min, 0)) * 100.0)::numeric,
            2
        ) as score_striking_volume,
        round(
            (
                percent_rank() over (
                    order by (coalesce(ko_win_pct, 0) * 0.6 + coalesce(kd_per_15m, 0) * 40.0)
                ) * 100.0
            )::numeric,
            2
        ) as score_power,
        round(
            (
                percent_rank() over (
                    order by (coalesce(td_avg_15m, 0) * 15.0 + coalesce(ctrl_time_pct, 0))
                ) * 100.0
            )::numeric,
            2
        ) as score_wrestling,
        round(
            (
                percent_rank() over (
                    order by (
                        coalesce(sub_avg_15m, 0) * 25.0
                        + coalesce(sub_win_pct, 0) * 0.5
                        + coalesce(advances_per_15m, 0) * 5.0
                    )
                ) * 100.0
            )::numeric,
            2
        ) as score_grappling,
        round(
            (
                percent_rank() over (
                    order by (
                        (coalesce(sig_str_defense_pct, 50.0) + coalesce(td_defense_pct, 50.0)) / 2.0
                    )
                ) * 100.0
            )::numeric,
            2
        ) as score_defense
    from base
    where total_stats_time_sec > 0
)

select
    b.*,
    case
        when r.fighter_id is null then null
        when r.score_wrestling >= 65
            and r.score_wrestling >= r.score_grappling
            and r.score_wrestling >= r.score_striking_volume
            and r.score_wrestling >= r.score_power
            then 'Wrestler de Controle'
        when r.score_grappling >= 65
            and r.score_grappling >= r.score_striking_volume
            and r.score_grappling >= r.score_power
            then 'Finalizador'
        when r.score_power >= 65
            and r.score_power >= r.score_striking_volume
            then 'Nocauteador'
        when r.score_striking_volume >= 65
            then 'Striker de Volume'
        else 'Equilibrado'
    end as style_archetype,
    r.score_striking_volume,
    r.score_power,
    r.score_wrestling,
    r.score_grappling,
    r.score_defense,
    now() as updated_at
from base b
left join radar_ranked r
    on b.fighter_id = r.fighter_id
