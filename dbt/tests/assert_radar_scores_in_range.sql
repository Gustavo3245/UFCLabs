-- Invariante: todas as notas do Radar de Estilo devem estar entre 0 e 100.
select
    fighter_id,
    score_striking_volume,
    score_power,
    score_wrestling,
    score_grappling,
    score_defense
from {{ ref('fighter_profiles') }}
where (score_striking_volume is not null and (score_striking_volume < 0 or score_striking_volume > 100))
   or (score_power is not null and (score_power < 0 or score_power > 100))
   or (score_wrestling is not null and (score_wrestling < 0 or score_wrestling > 100))
   or (score_grappling is not null and (score_grappling < 0 or score_grappling > 100))
   or (score_defense is not null and (score_defense < 0 or score_defense > 100))
