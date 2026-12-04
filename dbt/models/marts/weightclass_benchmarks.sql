with completed_fights as (
    select *
    from {{ ref('stg_espn__fights') }}
    where status = 'completed'
      and weight_class_pt is not null
),

bouts as (
    select *
    from {{ ref('int_fighter_bouts') }}
    where weight_class_pt is not null
),

fight_level as (
    select
        weight_class_pt,
        count(*)::int as total_fights,
        {{ safe_pct("count(*) filter (where method_group = 'KO/TKO')", "count(*)") }}
            as ko_rate_pct,
        {{ safe_pct("count(*) filter (where method_group = 'Finalização')", "count(*)") }}
            as sub_rate_pct,
        {{ safe_pct("count(*) filter (where method_group like 'Decisão%')", "count(*)") }}
            as dec_rate_pct,
        round(avg(total_fight_time_sec))::int as avg_fight_duration_sec
    from completed_fights
    group by weight_class_pt
),

fighter_level as (
    select
        weight_class_pt,
        round(avg(fighter_height_cm)::numeric, 1) as avg_height_cm,
        round(avg(fighter_reach_cm)::numeric, 1) as avg_reach_cm,
        round(avg(fighter_age_at_fight) filter (where is_win)::numeric, 1) as avg_winner_age,
        round(avg(fighter_age_at_fight) filter (where is_loss)::numeric, 1) as avg_loser_age,
        {{ safe_pct(
            "count(*) filter (where is_win and reach_diff_cm > 0)",
            "count(*) filter (where (is_win or is_loss) and reach_diff_cm > 0)"
        ) }} as reach_advantage_win_pct
    from bouts
    group by weight_class_pt
)

select
    fl.weight_class_pt,
    fl.total_fights,
    ft.avg_height_cm,
    ft.avg_reach_cm,
    ft.avg_winner_age,
    ft.avg_loser_age,
    fl.ko_rate_pct,
    fl.sub_rate_pct,
    fl.dec_rate_pct,
    fl.avg_fight_duration_sec,
    ft.reach_advantage_win_pct,
    now() as updated_at
from fight_level fl
left join fighter_level ft
    on fl.weight_class_pt = ft.weight_class_pt
order by fl.total_fights desc, fl.weight_class_pt asc
