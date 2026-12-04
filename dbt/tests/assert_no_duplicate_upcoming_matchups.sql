-- Invariante: não pode haver confronto duplicado (mesmo evento e mesmo par de lutadores) no próximo card.
select
    event_id,
    least(fighter_a_id, fighter_b_id) as fighter_1,
    greatest(fighter_a_id, fighter_b_id) as fighter_2,
    count(*) as occurrences
from {{ ref('upcoming_card_matchups') }}
group by 1, 2, 3
having count(*) > 1
