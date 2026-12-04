-- Invariante: altura convertida em cm deve estar na faixa fisiológica plausível (140 cm a 230 cm).
select
    fighter_id,
    full_name,
    height_cm
from {{ ref('stg_espn__fighters') }}
where height_cm is not null
  and (height_cm < 140 or height_cm > 230)
