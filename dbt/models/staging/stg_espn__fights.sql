with source as (
    select *
    from {{ source('espn', 'espn_fights') }}
),

weight_classes as (
    select
        lower(weight_class_en) as weight_class_en_lower,
        weight_class_pt
    from {{ ref('weight_class_translations') }}
),

normalized as (
    select
        s.*,
        trim(
            regexp_replace(
                regexp_replace(
                    regexp_replace(
                        coalesce(s.weight_class_raw, ''),
                        '\m(UFC|Interim|Title|Championship|Bout)\M',
                        '',
                        'gi'
                    ),
                    '\mCatchweight\M',
                    'Catch Weight',
                    'gi'
                ),
                '\s+',
                ' ',
                'g'
            )
        ) as cleaned_weight_class_en,
        {{ mm_ss_to_sec('s.finish_clock_raw') }} as finish_time_sec,
        lower(coalesce(s.method_display_raw, s.method_name_raw, '')) as method_lower
    from source s
)

select
    n.fight_id,
    n.fight_url,
    n.event_id,
    n.bout_order,
    nullif(trim(n.card_segment), '') as card_segment,
    n.fighter_a_id,
    n.fighter_b_id,
    n.winner_id,
    (n.method_lower like '%draw%') as is_draw,
    (
        n.method_lower like '%no contest%'
        or n.method_lower like '%overturned%'
        or n.method_lower = 'nc'
    ) as is_no_contest,
    nullif(n.cleaned_weight_class_en, '') as weight_class_en,
    coalesce(wc.weight_class_pt, nullif(n.cleaned_weight_class_en, '')) as weight_class_pt,
    n.is_title_bout,
    n.scheduled_rounds,
    case
        when n.status <> 'completed' then null
        when n.method_lower like '%ko%' or n.method_lower like '%doctor%' then 'KO/TKO'
        when n.method_lower like '%sub%' then 'Finalização'
        when n.method_lower like '%unanimous%' then 'Decisão Unânime'
        when n.method_lower like '%split%' then 'Decisão Dividida'
        when n.method_lower like '%majority%' then 'Decisão Majoritária'
        when n.method_lower <> '' then 'Outros'
        else null
    end as method_group,
    nullif(trim(n.method_display_raw), '') as method_detail,
    n.finish_round,
    n.finish_time_sec,
    case
        when n.status = 'completed'
            and n.finish_round is not null
            and n.finish_time_sec is not null
            then ((n.finish_round - 1) * 300) + n.finish_time_sec
        else null
    end as total_fight_time_sec,
    nullif(trim(n.referee_name), '') as referee_name,
    n.status,
    n.scraped_at
from normalized n
left join weight_classes wc
    on lower(n.cleaned_weight_class_en) = wc.weight_class_en_lower
