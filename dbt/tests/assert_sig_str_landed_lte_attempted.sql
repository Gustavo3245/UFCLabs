-- Invariante: golpes significativos conectados nunca podem superar golpes tentados.
select
    fight_id,
    fighter_id,
    sig_str_landed,
    sig_str_attempted
from {{ ref('stg_espn__fight_stats') }}
where sig_str_landed > sig_str_attempted
