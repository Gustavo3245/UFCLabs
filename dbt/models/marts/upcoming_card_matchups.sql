{{ config(
    post_hook=[
        "create index if not exists idx_marts_upcoming_event_date on {{ this }} (event_date asc, bout_order asc)",
        "create index if not exists idx_marts_upcoming_brazilian on {{ this }} (has_brazilian)"
    ]
) }}

with upcoming_fights as (
    select
        f.fight_id,
        f.event_id,
        e.event_name,
        e.event_date,
        e.city as event_city,
        e.country as event_country,
        f.bout_order,
        f.card_segment,
        f.weight_class_pt,
        f.is_title_bout,
        f.scheduled_rounds,
        f.fighter_a_id,
        f.fighter_b_id
    from {{ ref('stg_espn__fights') }} f
    inner join {{ ref('stg_espn__events') }} e
        on f.event_id = e.event_id
    where f.status = 'upcoming'
),

paired as (
    select
        uf.fight_id,
        uf.event_id,
        uf.event_name,
        uf.event_date,
        uf.event_city,
        uf.event_country,
        uf.bout_order,
        uf.card_segment,
        uf.weight_class_pt,
        uf.is_title_bout,
        uf.scheduled_rounds,

        -- Lutador A
        uf.fighter_a_id,
        fa.full_name as fighter_a_name,
        fa.record_raw as fighter_a_record,
        fa.country_code as fighter_a_country,
        fa.is_brazilian as fighter_a_is_brazilian,
        fa.height_cm as fighter_a_height_cm,
        fa.reach_cm as fighter_a_reach_cm,
        fa.stance_pt as fighter_a_stance,
        fa.style_archetype as fighter_a_style,
        fa.sig_str_per_min as fighter_a_sig_str_per_min,
        fa.td_avg_15m as fighter_a_td_avg_15m,
        fa.td_defense_pct as fighter_a_td_defense_pct,
        fa.last3_wins as fighter_a_last3_wins,
        fa.current_streak as fighter_a_streak,

        -- Lutador B
        uf.fighter_b_id,
        fb.full_name as fighter_b_name,
        fb.record_raw as fighter_b_record,
        fb.country_code as fighter_b_country,
        fb.is_brazilian as fighter_b_is_brazilian,
        fb.height_cm as fighter_b_height_cm,
        fb.reach_cm as fighter_b_reach_cm,
        fb.stance_pt as fighter_b_stance,
        fb.style_archetype as fighter_b_style,
        fb.sig_str_per_min as fighter_b_sig_str_per_min,
        fb.td_avg_15m as fighter_b_td_avg_15m,
        fb.td_defense_pct as fighter_b_td_defense_pct,
        fb.last3_wins as fighter_b_last3_wins,
        fb.current_streak as fighter_b_streak,

        -- Diferenciais físicos (A - B)
        case
            when fa.height_cm is not null and fb.height_cm is not null then
                round((fa.height_cm - fb.height_cm)::numeric, 1)
            else null
        end as height_diff_cm,
        case
            when fa.reach_cm is not null and fb.reach_cm is not null then
                round((fa.reach_cm - fb.reach_cm)::numeric, 1)
            else null
        end as reach_diff_cm,
        case
            when uf.event_date is not null
                and fa.birth_date is not null
                and fb.birth_date is not null
                then round((((uf.event_date - fa.birth_date) - (uf.event_date - fb.birth_date)) / 365.25)::numeric, 1)
            else null
        end as age_diff_years,
        case
            when fa.stance_pt is not null and fb.stance_pt is not null then
                fa.stance_pt || ' vs. ' || fb.stance_pt
            else null
        end as stance_matchup,

        -- Choque de estilos e vantagens táticas
        case
            when fa.style_archetype is not null and fb.style_archetype is not null then
                fa.style_archetype || ' vs. ' || fb.style_archetype
            else null
        end as style_matchup_label,
        case
            when fa.sig_str_per_min is not null and fb.sig_str_per_min is not null then
                round((fa.sig_str_per_min - fb.sig_str_per_min)::numeric, 2)
            else null
        end as striking_diff_per_min,
        case
            when fa.td_avg_15m is not null then
                round((fa.td_avg_15m * (1.0 - coalesce(fb.td_defense_pct, 50.0) / 100.0))::numeric, 2)
            else null
        end as wrestling_edge_a,
        case
            when fb.td_avg_15m is not null then
                round((fb.td_avg_15m * (1.0 - coalesce(fa.td_defense_pct, 50.0) / 100.0))::numeric, 2)
            else null
        end as wrestling_edge_b,
        (coalesce(fa.is_brazilian, false) or coalesce(fb.is_brazilian, false)) as has_brazilian
    from upcoming_fights uf
    inner join {{ ref('fighter_profiles') }} fa
        on uf.fighter_a_id = fa.fighter_id
    inner join {{ ref('fighter_profiles') }} fb
        on uf.fighter_b_id = fb.fighter_id
)

select
    p.*,
    to_jsonb(
        array_remove(
            array[
                case
                    when p.reach_diff_cm >= 7.0 then
                        p.fighter_a_name || ' tem vantagem de +' || p.reach_diff_cm::text || ' cm de envergadura'
                    when p.reach_diff_cm <= -7.0 then
                        p.fighter_b_name || ' tem vantagem de +' || abs(p.reach_diff_cm)::text || ' cm de envergadura'
                    else null
                end,
                case
                    when p.height_diff_cm >= 7.0 then
                        p.fighter_a_name || ' é ' || p.height_diff_cm::text || ' cm mais alto'
                    when p.height_diff_cm <= -7.0 then
                        p.fighter_b_name || ' é ' || abs(p.height_diff_cm)::text || ' cm mais alto'
                    else null
                end,
                case
                    when p.stance_matchup in ('Destro vs. Canhoto', 'Canhoto vs. Destro') then
                        'Confronto de bases opostas (' || p.stance_matchup || ')'
                    else null
                end,
                case
                    when p.fighter_a_is_brazilian and p.fighter_b_is_brazilian then
                        'Duelo brasileiro no card: ' || p.fighter_a_name || ' vs. ' || p.fighter_b_name
                    when p.fighter_a_is_brazilian then
                        'Brasil no octógono com ' || p.fighter_a_name
                    when p.fighter_b_is_brazilian then
                        'Brasil no octógono com ' || p.fighter_b_name
                    else null
                end,
                case
                    when p.style_matchup_label is not null
                        and p.fighter_a_style <> p.fighter_b_style
                        then 'Choque de estilos: ' || p.style_matchup_label
                    else null
                end,
                case
                    when p.fighter_a_streak >= 2 then
                        p.fighter_a_name || ' chega em sequência de ' || p.fighter_a_streak::text || ' vitórias no UFC'
                    when p.fighter_b_streak >= 2 then
                        p.fighter_b_name || ' chega em sequência de ' || p.fighter_b_streak::text || ' vitórias no UFC'
                    else null
                end
            ],
            null
        )
    ) as insights_json,
    now() as updated_at
from paired p
order by p.event_date asc nulls last, p.bout_order asc nulls last
