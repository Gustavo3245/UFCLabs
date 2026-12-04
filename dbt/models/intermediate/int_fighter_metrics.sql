with bouts as (
    select *
    from {{ ref('int_fighter_bouts') }}
),

primary_division as (
    select distinct on (fighter_id)
        fighter_id,
        weight_class_pt as primary_weight_class_pt
    from (
        select
            fighter_id,
            weight_class_pt,
            count(*) as bout_count,
            max(event_date) as last_event_date
        from bouts
        where weight_class_pt is not null
        group by fighter_id, weight_class_pt
    ) ranked_divisions
    order by fighter_id, bout_count desc, last_event_date desc nulls last
),

streak_base as (
    select
        fighter_id,
        outcome_code,
        row_number() over (
            partition by fighter_id
            order by event_date desc nulls last, fight_id desc
        ) as seq_pos
    from bouts
    where not is_no_contest
),

streak_calc as (
    select
        s.fighter_id,
        case
            when first_val.outcome_code = 'W' then count(*)::int
            when first_val.outcome_code = 'L' then (-count(*))::int
            else 0
        end as current_streak
    from streak_base s
    inner join (
        select fighter_id, outcome_code
        from streak_base
        where seq_pos = 1
    ) first_val
        on s.fighter_id = first_val.fighter_id
    left join (
        select
            b.fighter_id,
            min(b.seq_pos) as first_break_pos
        from streak_base b
        inner join streak_base f
            on b.fighter_id = f.fighter_id
            and f.seq_pos = 1
        where b.outcome_code <> f.outcome_code
        group by b.fighter_id
    ) brk
        on s.fighter_id = brk.fighter_id
    where brk.first_break_pos is null or s.seq_pos < brk.first_break_pos
    group by s.fighter_id, first_val.outcome_code
),

aggregated as (
    select
        b.fighter_id,
        count(*)::int as ufc_fights,
        count(*) filter (where b.is_win)::int as ufc_wins,
        count(*) filter (where b.is_loss)::int as ufc_losses,
        count(*) filter (where b.is_draw)::int as ufc_draws,
        count(*) filter (where b.is_no_contest)::int as ufc_no_contests,
        max(b.event_date) as last_fight_date,

        -- Taxas de vitória por método
        {{ safe_pct(
            "count(*) filter (where b.is_win and b.method_group in ('KO/TKO', 'Finalização'))",
            "count(*) filter (where b.is_win)"
        ) }} as finish_rate_pct,
        {{ safe_pct(
            "count(*) filter (where b.is_win and b.method_group = 'KO/TKO')",
            "count(*) filter (where b.is_win)"
        ) }} as ko_win_pct,
        {{ safe_pct(
            "count(*) filter (where b.is_win and b.method_group = 'Finalização')",
            "count(*) filter (where b.is_win)"
        ) }} as sub_win_pct,
        {{ safe_pct(
            "count(*) filter (where b.is_win and b.method_group like 'Decisão%')",
            "count(*) filter (where b.is_win)"
        ) }} as dec_win_pct,

        -- Tempo total com estatísticas registradas
        coalesce(sum(b.total_fight_time_sec) filter (where b.has_fight_stats), 0)::int
            as total_stats_time_sec,

        -- Métricas de carreira (striking, grappling e defesa)
        {{ safe_rate_per_min(
            "sum(b.sig_str_landed) filter (where b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.has_fight_stats)"
        ) }} as sig_str_per_min,
        {{ safe_rate_per_min(
            "sum(b.opp_sig_str_landed) filter (where b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.has_fight_stats)"
        ) }} as sig_str_absorbed_min,
        {{ safe_pct(
            "sum(b.sig_str_landed) filter (where b.has_fight_stats)",
            "sum(b.sig_str_attempted) filter (where b.has_fight_stats)"
        ) }} as sig_str_accuracy_pct,
        {{ safe_pct(
            "sum(b.opp_sig_str_attempted - b.opp_sig_str_landed) filter (where b.has_fight_stats)",
            "sum(b.opp_sig_str_attempted) filter (where b.has_fight_stats)"
        ) }} as sig_str_defense_pct,

        {{ safe_rate_per_15m(
            "sum(b.td_landed) filter (where b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.has_fight_stats)"
        ) }} as td_avg_15m,
        {{ safe_pct(
            "sum(b.td_landed) filter (where b.has_fight_stats)",
            "sum(b.td_attempted) filter (where b.has_fight_stats)"
        ) }} as td_accuracy_pct,
        {{ safe_pct(
            "sum(b.opp_td_attempted - b.opp_td_landed) filter (where b.has_fight_stats)",
            "sum(b.opp_td_attempted) filter (where b.has_fight_stats)"
        ) }} as td_defense_pct,
        {{ safe_rate_per_15m(
            "sum(b.sub_attempts) filter (where b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.has_fight_stats)"
        ) }} as sub_avg_15m,
        {{ safe_rate_per_15m(
            "sum(b.advances) filter (where b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.has_fight_stats)"
        ) }} as advances_per_15m,
        {{ safe_rate_per_15m(
            "sum(b.knockdowns) filter (where b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.has_fight_stats)"
        ) }} as kd_per_15m,
        {{ safe_pct(
            "sum(b.ctrl_time_sec) filter (where b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.has_fight_stats)"
        ) }} as ctrl_time_pct,

        -- Momento recente (últimas 3 lutas concluídas no UFC)
        count(*) filter (where b.recency_rank <= 3)::int as last3_fights,
        count(*) filter (where b.recency_rank <= 3 and b.is_win)::int as last3_wins,
        {{ safe_rate_per_min(
            "sum(b.sig_str_landed) filter (where b.recency_rank <= 3 and b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.recency_rank <= 3 and b.has_fight_stats)"
        ) }} as last3_sig_str_per_min,
        {{ safe_rate_per_15m(
            "sum(b.td_landed) filter (where b.recency_rank <= 3 and b.has_fight_stats)",
            "sum(b.total_fight_time_sec) filter (where b.recency_rank <= 3 and b.has_fight_stats)"
        ) }} as last3_td_avg_15m
    from bouts b
    group by b.fighter_id
)

select
    a.*,
    pd.primary_weight_class_pt,
    coalesce(sc.current_streak, 0) as current_streak
from aggregated a
left join primary_division pd
    on a.fighter_id = pd.fighter_id
left join streak_calc sc
    on a.fighter_id = sc.fighter_id
