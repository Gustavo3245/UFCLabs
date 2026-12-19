with source as (
    select *
    from {{ source('espn', 'espn_fighters') }}
),

weight_classes as (
    select
        lower(weight_class_en) as weight_class_en_lower,
        weight_class_pt
    from {{ ref('weight_class_translations') }}
),

cleaned as (
    select
        s.fighter_id,
        s.fighter_url,
        trim(s.full_name) as full_name,
        lower(trim(s.full_name)) as normalized_name,
        nullif(trim(s.first_name), '') as first_name,
        nullif(trim(s.last_name), '') as last_name,
        nullif(trim(s.nickname), '') as nickname,
        nullif(trim(s.gender), '') as gender,
        s.is_active,
        {{ inches_to_cm('s.height_inches') }} as height_cm,
        {{ lbs_to_kg('s.weight_lbs') }} as weight_kg,
        {{ inches_to_cm('s.reach_inches') }} as reach_cm,
        s.stance_raw,
        case lower(trim(coalesce(s.stance_raw, '')))
            when 'orthodox' then 'Destro'
            when 'southpaw' then 'Canhoto'
            when 'switch' then 'Ambidestro'
            when 'open stance' then 'Base Aberta'
            when 'sideways' then 'Lateral'
            else null
        end as stance_pt,
        case
            when s.dob_raw is not null and trim(s.dob_raw) <> '' then
                ((s.dob_raw)::timestamptz at time zone 'UTC')::date
            else null
        end as birth_date,
        nullif(trim(s.citizenship), '') as nationality,
        nullif(upper(trim(s.country_code)), '') as country_code,
        (
            upper(trim(coalesce(s.country_code, ''))) = 'BRA'
            or lower(coalesce(s.citizenship, '')) like '%brazil%'
            or lower(coalesce(s.citizenship, '')) like '%brasil%'
        ) as is_brazilian,
        (
            lower(trim(s.full_name)) in ('tba', 'tbd', 'opponent tba', 'opponent tbd', 'unknown')
            or lower(trim(coalesce(s.last_name, ''))) in ('tba', 'tbd')
        ) as is_placeholder_fighter,
        nullif(trim(s.association_name), '') as team_name,
        nullif(trim(s.weight_class_raw), '') as default_weight_class_en,
        wc.weight_class_pt as default_weight_class_pt,
        s.record_raw,
        case
            when s.record_raw ~ '^\d+-\d+(-\d+)?' then
                split_part(regexp_replace(s.record_raw, '[^0-9-].*$', ''), '-', 1)::int
            else null
        end as career_wins,
        case
            when s.record_raw ~ '^\d+-\d+(-\d+)?' then
                split_part(regexp_replace(s.record_raw, '[^0-9-].*$', ''), '-', 2)::int
            else null
        end as career_losses,
        case
            when s.record_raw ~ '^\d+-\d+-\d+' then
                split_part(regexp_replace(s.record_raw, '[^0-9-].*$', ''), '-', 3)::int
            else 0
        end as career_draws,
        s.scraped_at
    from source s
    left join weight_classes wc
        on lower(trim(coalesce(s.weight_class_raw, ''))) = wc.weight_class_en_lower
)

select *
from cleaned
